"""
Event services for core event functionality.

Provides atomic operations for event CRUD with proper ownership validation.
"""

from datetime import datetime, date
from django.db import transaction
from django.core.exceptions import ValidationError
from ..models import Event
from ..exceptions import NotOwnerError, BadRangeError
from .base import BaseEventService
from common.timezones import parse_tz, normalize_all_day, to_utc


class EventService(BaseEventService):
    """
    Service class for event operations.
    """
    
    @staticmethod
    @transaction.atomic
    def create_event(*, owner, data: dict) -> Event:
        """
        Create a new event with atomic transaction.
        
        Args:
            owner: User who owns the event
            data: Event data dictionary
            
        Returns:
            Event: The created event
            
        Raises:
            ValidationError: If event data is invalid
        """
        # Handle all-day events
        if data.get('is_all_day') and 'date' in data:
            event_date = data.pop('date')
            if isinstance(event_date, str):
                event_date = date.fromisoformat(event_date)
            
            # Get user timezone
            try:
                user_tz = parse_tz(owner.timezone)
            except ValueError:
                user_tz = parse_tz('UTC')
            
            # Convert to UTC start/end times
            start_utc, end_utc = normalize_all_day(event_date, user_tz)
            data['start_time'] = start_utc
            data['end_time'] = end_utc
        
        # Ensure owner is set correctly
        data['owner'] = owner
        
        # Create and validate the event
        event = Event(**data)
        event.full_clean()
        event.save()
        
        return event
    
    @staticmethod
    @transaction.atomic
    def update_event(*, event: Event, data: dict, actor) -> Event:
        """
        Update an existing event with ownership validation.
        
        Args:
            event: Event to update
            data: Updated event data
            actor: User performing the update
            
        Returns:
            Event: The updated event
            
        Raises:
            NotOwnerError: If actor is not the event owner
            ValidationError: If event data is invalid
        """
        # Validate ownership
        if event.owner != actor:
            raise NotOwnerError("Only the event owner can update this event")
        
        # Update fields
        for field, value in data.items():
            if field != 'owner':  # Prevent owner changes
                setattr(event, field, value)
        
        # Validate and save
        event.full_clean()
        event.save()
        
        return event
    
    @staticmethod
    @transaction.atomic
    def delete_event(*, event: Event, actor) -> None:
        """
        Delete an event with ownership validation.
        
        Args:
            event: Event to delete
            actor: User performing the deletion
            
        Raises:
            NotOwnerError: If actor is not the event owner
        """
        # Validate ownership
        if event.owner != actor:
            raise NotOwnerError("Only the event owner can delete this event")
        
        event.delete()
    
    @staticmethod
    def list_events(*, owner, start: datetime, end: datetime):
        """
        List events for a user within a time range.
        
        Args:
            owner: User to get events for
            start: Start of time range (timezone-aware)
            end: End of time range (timezone-aware)
            
        Returns:
            QuerySet: Events owned by the user within the time range
            
        Raises:
            BadRangeError: If time range is invalid
        """
        # Validate timezone awareness
        if not start.tzinfo:
            raise BadRangeError("Start time must be timezone-aware")
        
        if not end.tzinfo:
            raise BadRangeError("End time must be timezone-aware")
        
        # Validate range
        if start >= end:
            raise BadRangeError("Start time must be before end time")
        
        # Convert to UTC for consistent querying
        start_utc = to_utc(start)
        end_utc = to_utc(end)
        
        # Use model manager methods for efficient querying
        return Event.objects.for_user(owner.id).overlapping(start_utc, end_utc).order_by_start()


# Convenience functions for backward compatibility
def create_event(*, owner, data: dict) -> Event:
    """Create a new event with atomic transaction."""
    return EventService.create_event(owner=owner, data=data)


def update_event(*, event: Event, data: dict, actor) -> Event:
    """Update an existing event with ownership validation."""
    return EventService.update_event(event=event, data=data, actor=actor)


def delete_event(*, event: Event, actor) -> None:
    """Delete an event with ownership validation."""
    return EventService.delete_event(event=event, actor=actor)


def list_events(*, owner, start: datetime, end: datetime):
    """List events for a user within a time range."""
    return EventService.list_events(owner=owner, start=start, end=end)
