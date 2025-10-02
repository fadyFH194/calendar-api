"""
Recurrence services for recurring event functionality.

Provides atomic operations for event series management with proper validation.
"""

from datetime import datetime, timedelta
from typing import Union
from uuid import UUID
from django.db import transaction
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from rest_framework.exceptions import ValidationError as DRFValidationError
from ..models import Event, EventSeries, RecurrenceRule, EventException, EventExceptionType, RecurrenceFrequency
from ..exceptions import NotOwnerError
from .base import BaseEventService
from ..recurrence_utils import (
    parse_byweekday, to_rrule_weekdays, duration_of, 
    make_instance_id, clip_end_exclusive, cap_instances
)
import dateutil.rrule as rrule

User = get_user_model()


class RecurrenceService(BaseEventService):
    """
    Service class for recurrence operations.
    """
    
    @staticmethod
    @transaction.atomic
    def create_event_series(*, owner: User, master_event_data: dict, rule_data: dict) -> EventSeries:
        """
        Create a new event series with master event and recurrence rule.
        
        Args:
            owner: User creating the series
            master_event_data: Event data for the master event
            rule_data: Recurrence rule data
            
        Returns:
            Created EventSeries instance
            
        Raises:
            ValidationError: If validation fails
        """
        from ..serializers import EventSerializer, RecurrenceRuleCreateSerializer
        
        # Validate master event data
        event_serializer = EventSerializer(data=master_event_data)
        if not event_serializer.is_valid():
            raise DRFValidationError({"master_event": event_serializer.errors})
        
        # Create master event directly (bypass serializer's create method)
        master_event = Event.objects.create(
            title=master_event_data['title'],
            description=master_event_data.get('description', ''),
            start_time=master_event_data['start_time'],
            end_time=master_event_data['end_time'],
            is_all_day=master_event_data.get('is_all_day', False),
            owner=owner
        )
        
        # Validate rule data
        rule_serializer = RecurrenceRuleCreateSerializer(data=rule_data)
        if not rule_serializer.is_valid():
            raise DRFValidationError({"rule": rule_serializer.errors})
        
        # Create recurrence rule
        rule = rule_serializer.save()
        
        # Create event series
        series = EventSeries.objects.create(
            owner=owner,
            master_event=master_event,
            rule=rule
        )
        
        return series
    
    @staticmethod
    @transaction.atomic
    def compute_occurrences(*, series: EventSeries, start: datetime, end: datetime) -> list[dict]:
        """
        Compute occurrences for a series within a time window.
        
        Args:
            series: EventSeries to compute occurrences for
            start: Start of time window (UTC, inclusive)
            end: End of time window (UTC, exclusive)
            
        Returns:
            List of occurrence dictionaries ready for EventInstanceSerializer
            
        Raises:
            ValidationError: If validation fails
        """
        # Validate inputs
        if start >= end:
            raise DRFValidationError("start must be before end")
        
        if not start.tzinfo or not end.tzinfo:
            raise DRFValidationError("start and end must be timezone-aware")
        
        # Build rrule
        dtstart = series.master_event.start_time
        rule = series.rule
        
        # Map frequency
        freq_map = {
            RecurrenceFrequency.DAILY: rrule.DAILY,
            RecurrenceFrequency.WEEKLY: rrule.WEEKLY,
            RecurrenceFrequency.MONTHLY: rrule.MONTHLY,
            RecurrenceFrequency.YEARLY: rrule.YEARLY,
        }
        
        rrule_freq = freq_map[rule.freq]
        
        # Build rrule kwargs
        rrule_kwargs = {
            'freq': rrule_freq,
            'interval': rule.interval,
            'dtstart': dtstart,
            'wkst': rule.wkst
        }
        
        # Add byweekday if specified
        if rule.byweekday:
            weekdays = parse_byweekday(rule.byweekday)
            rrule_kwargs['byweekday'] = to_rrule_weekdays(weekdays)
        
        # Add count or until
        if rule.count:
            rrule_kwargs['count'] = rule.count
        elif rule.until:
            rrule_kwargs['until'] = rule.until
        
        # Generate occurrences
        try:
            occurrences = list(rrule.rrule(**rrule_kwargs))
        except Exception as e:
            raise DRFValidationError(f"Invalid recurrence rule: {e}")
        
        # Convert to occurrence dictionaries
        duration = duration_of(series.master_event)
        instances = []
        
        for occurrence_start in occurrences:
            occurrence_end = occurrence_start + duration
            instance_id = make_instance_id(series.id, occurrence_start)
            
            instances.append({
                'series_id': series.id,
                'instance_id': instance_id,
                'start_time': occurrence_start,
                'end_time': occurrence_end,
                'is_all_day': series.master_event.is_all_day,
                'title': series.master_event.title,
                'description': series.master_event.description,
                'source': 'MASTER',
                'event_id': None
            })
        
        # Apply exceptions
        exceptions = EventException.objects.filter(series=series)
        for exception in exceptions:
            if exception.type == EventExceptionType.CANCEL:
                # Remove cancelled occurrences
                instances = [inst for inst in instances 
                           if inst['start_time'] != exception.occurrence_start]
            elif exception.type == EventExceptionType.MODIFY and exception.modified_event:
                # Replace with modified event
                for i, inst in enumerate(instances):
                    if inst['start_time'] == exception.occurrence_start:
                        instances[i] = {
                            'series_id': series.id,
                            'instance_id': inst['instance_id'],
                            'start_time': exception.modified_event.start_time,
                            'end_time': exception.modified_event.end_time,
                            'is_all_day': exception.modified_event.is_all_day,
                            'title': exception.modified_event.title,
                            'description': exception.modified_event.description,
                            'source': 'EXCEPTION',
                            'event_id': exception.modified_event.id
                        }
                        break
        
        # Filter by time window and cap
        # Convert to tuples for clip_end_exclusive
        instance_tuples = [(inst['start_time'], inst['end_time'], inst) for inst in instances]
        filtered_tuples = clip_end_exclusive(instance_tuples, start, end)
        instances = [inst[2] for inst in filtered_tuples]  # Extract the instance dict
        instances = cap_instances(instances, max_count=1000)
        
        return instances
    
    @staticmethod
    def list_series_instances(*, series: EventSeries, start: datetime, end: datetime) -> list[dict]:
        """
        List instances for a series within a time window.
        
        Args:
            series: EventSeries to get instances for
            start: Start of time window (UTC, inclusive)
            end: End of time window (UTC, exclusive)
            
        Returns:
            List of instance dictionaries
        """
        return RecurrenceService.compute_occurrences(series=series, start=start, end=end)
    
    @staticmethod
    def list_user_instances(*, user: User, start: datetime, end: datetime) -> list[dict]:
        """
        List all instances for a user (owned ∪ invited series).
        
        Args:
            user: User to get instances for
            start: Start of time window (UTC, inclusive)
            end: End of time window (UTC, exclusive)
            
        Returns:
            List of instance dictionaries
        """
        from ..models import EventAttendee
        
        # Get owned series
        owned_series = EventSeries.objects.filter(owner=user)
        
        # Get invited series via master event attendees
        attendee_event_ids = EventAttendee.objects.filter(user=user).values_list('event_id', flat=True)
        invited_series = EventSeries.objects.filter(master_event_id__in=attendee_event_ids)
        
        # Combine and deduplicate
        all_series = (owned_series | invited_series).distinct()
        
        # Get instances for all series
        all_instances = []
        for series in all_series:
            instances = RecurrenceService.compute_occurrences(series=series, start=start, end=end)
            all_instances.extend(instances)
        
        # Sort by start time
        all_instances.sort(key=lambda x: x['start_time'])
        
        # Ensure series_id is string for consistency
        for instance in all_instances:
            if isinstance(instance['series_id'], UUID):
                instance['series_id'] = str(instance['series_id'])
        
        return all_instances
    
    @staticmethod
    @transaction.atomic
    def create_exception(*, series: EventSeries, actor: User, data: dict) -> EventException:
        """
        Create an exception for a series occurrence.
        
        Args:
            series: EventSeries to create exception for
            actor: User creating the exception (must be series owner)
            data: Exception data
            
        Returns:
            Created EventException instance
            
        Raises:
            NotOwnerError: If actor is not the series owner
            ValidationError: If validation fails
        """
        # Security: only series owner can create exceptions
        if series.owner != actor:
            raise NotOwnerError("Only series owner can create exceptions")
        
        exception_type = data['type']
        occurrence_start = data['occurrence_start']
        
        # Handle string datetime
        if isinstance(occurrence_start, str):
            try:
                occurrence_start = datetime.fromisoformat(occurrence_start.replace('Z', '+00:00'))
            except ValueError:
                raise DRFValidationError("Invalid occurrence_start format")
        
        # Validate occurrence_start is timezone-aware
        if not occurrence_start.tzinfo:
            raise DRFValidationError("occurrence_start must be timezone-aware")
        
        # Convert to UTC
        from datetime import timezone
        occurrence_start = occurrence_start.astimezone(timezone.utc)
        
        # Validate that the occurrence actually exists in the series
        # Check if this occurrence would be generated by the series
        try:
            # Get a small window around the occurrence to check if it exists
            window_start = occurrence_start - timedelta(minutes=1)
            window_end = occurrence_start + timedelta(minutes=1)
            occurrences = RecurrenceService.compute_occurrences(series=series, start=window_start, end=window_end)
            
            # Check if any occurrence matches exactly
            matching_occurrence = any(
                abs((occ['start_time'] - occurrence_start).total_seconds()) < 1
                for occ in occurrences
            )
            
            if not matching_occurrence:
                raise DRFValidationError({"occurrence_start": "Occurrence does not exist in series"})
        except Exception as e:
            if isinstance(e, DRFValidationError):
                raise
            raise DRFValidationError("Invalid occurrence for series")
        
        # For MODIFY type, create modified event
        modified_event = None
        if exception_type == EventExceptionType.MODIFY:
            # Create modified event
            modified_event = Event.objects.create(
                title=data.get('title', series.master_event.title),
                description=data.get('description', series.master_event.description),
                start_time=data['start_time'],
                end_time=data['end_time'],
                is_all_day=data.get('is_all_day', series.master_event.is_all_day),
                owner=series.owner
            )
        
        # Create or update exception
        exception, created = EventException.objects.update_or_create(
            series=series,
            occurrence_start=occurrence_start,
            defaults={
                'type': exception_type,
                'modified_event': modified_event
            }
        )
        
        return exception
    
    @staticmethod
    @transaction.atomic
    def split_series_this_and_future(*, series: EventSeries, actor: User, occurrence_start: datetime, new_master_data: dict | None = None, new_rule_data: dict | None = None) -> tuple[EventSeries, EventSeries]:
        """
        Split a series "this and future" at a specific occurrence.
        
        Args:
            series: EventSeries to split
            actor: User splitting the series (must be series owner)
            occurrence_start: Start time of occurrence to split at
            new_master_data: Optional new master event data
            new_rule_data: Optional new rule data
            
        Returns:
            Tuple of (old_series, new_series)
            
        Raises:
            NotOwnerError: If actor is not the series owner
            ValidationError: If validation fails
        """
        # Security: only series owner can split series
        if series.owner != actor:
            raise NotOwnerError("Only series owner can split series")
        
        # Handle string datetime
        if isinstance(occurrence_start, str):
            occurrence_start = datetime.fromisoformat(occurrence_start.replace('Z', '+00:00'))
        
        # Validate occurrence_start is timezone-aware
        if not occurrence_start.tzinfo:
            raise DRFValidationError("occurrence_start must be timezone-aware")
        
        # Convert to UTC
        from datetime import timezone
        occurrence_start = occurrence_start.astimezone(timezone.utc)
        
        # Update old series rule to end before occurrence
        old_rule = series.rule
        old_rule.until = occurrence_start
        old_rule.save()
        
        # Create new master event if provided
        if new_master_data:
            new_master = Event.objects.create(
                title=new_master_data['title'],
                description=new_master_data.get('description', ''),
                start_time=new_master_data['start_time'],
                end_time=new_master_data['end_time'],
                is_all_day=new_master_data.get('is_all_day', False),
                owner=series.owner
            )
        else:
            # Create a copy of the existing master event with updated start time
            original_master = series.master_event
            duration = original_master.end_time - original_master.start_time
            new_start_time = occurrence_start
            new_end_time = new_start_time + duration
            
            new_master = Event.objects.create(
                title=original_master.title,
                description=original_master.description,
                start_time=new_start_time,
                end_time=new_end_time,
                is_all_day=original_master.is_all_day,
                owner=series.owner
            )
        
        # Create new rule if provided
        if new_rule_data:
            from ..serializers import RecurrenceRuleCreateSerializer
            rule_serializer = RecurrenceRuleCreateSerializer(data=new_rule_data)
            if not rule_serializer.is_valid():
                raise DRFValidationError({"rule": rule_serializer.errors})
            new_rule = rule_serializer.save()
        else:
            # Use existing rule
            new_rule = old_rule
        
        # Create new series
        new_series = EventSeries.objects.create(
            owner=series.owner,
            master_event=new_master,
            rule=new_rule
        )
        
        return series, new_series
    
    @staticmethod
    @transaction.atomic
    def delete_series(*, series: EventSeries, actor: User) -> None:
        """
        Delete an event series.
        
        Args:
            series: EventSeries to delete
            actor: User deleting the series (must be series owner)
            
        Raises:
            NotOwnerError: If actor is not the series owner
        """
        # Security: only series owner can delete series
        if series.owner != actor:
            raise NotOwnerError("Only series owner can delete series")
        
        # Store master event ID for verification
        master_event_id = series.master_event.id
        
        # Delete the series (cascade will handle master_event and rule)
        series.delete()
        
        # Verify master event was deleted (it should be due to CASCADE)
        if Event.objects.filter(id=master_event_id).exists():
            # If cascade didn't work, manually delete the master event
            Event.objects.filter(id=master_event_id).delete()


# Convenience functions for backward compatibility
def create_event_series(*, owner: User, master_event_data: dict, rule_data: dict) -> EventSeries:
    """Create a new event series with master event and recurrence rule."""
    return RecurrenceService.create_event_series(owner=owner, master_event_data=master_event_data, rule_data=rule_data)


def compute_occurrences(*, series: EventSeries, start: datetime, end: datetime) -> list[dict]:
    """Compute occurrences for a series within a time window."""
    return RecurrenceService.compute_occurrences(series=series, start=start, end=end)


def list_series_instances(*, series: EventSeries, start: datetime, end: datetime) -> list[dict]:
    """List instances for a series within a time window."""
    return RecurrenceService.list_series_instances(series=series, start=start, end=end)


def list_user_instances(*, user: User, start: datetime, end: datetime) -> list[dict]:
    """List all instances for a user (owned ∪ invited series)."""
    return RecurrenceService.list_user_instances(user=user, start=start, end=end)


def create_exception(*, series: EventSeries, actor: User, data: dict) -> EventException:
    """Create an exception for a series occurrence."""
    return RecurrenceService.create_exception(series=series, actor=actor, data=data)


def split_series_this_and_future(*, series: EventSeries, actor: User, occurrence_start: datetime, new_master_data: dict | None = None, new_rule_data: dict | None = None) -> tuple[EventSeries, EventSeries]:
    """Split a series "this and future" at a specific occurrence."""
    return RecurrenceService.split_series_this_and_future(series=series, actor=actor, occurrence_start=occurrence_start, new_master_data=new_master_data, new_rule_data=new_rule_data)


def delete_series(*, series: EventSeries, actor: User) -> None:
    """Delete an event series."""
    return RecurrenceService.delete_series(series=series, actor=actor)
