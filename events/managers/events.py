"""
Event managers and querysets.

Handles core event functionality including overlap detection and user-scoped queries.
"""

from django.db import models
from django.core.exceptions import ValidationError
from .base import BaseQuerySet, BaseManager


class EventQuerySet(BaseQuerySet):
    """
    Custom QuerySet for Event model with optimized query methods.
    
    Provides efficient overlap detection and user-scoped filtering.
    Uses standard Django ORM queries for maximum compatibility.
    """
    
    def for_user(self, user_id):
        """
        Filter events by owner.
        
        Args:
            user_id: UUID of the user to filter by
            
        Returns:
            QuerySet: Events owned by the specified user
        """
        return self.filter(owner_id=user_id)
    
    def order_by_start(self):
        """
        Order events by start time, then by ID for consistent ordering.
        
        Returns:
            QuerySet: Events ordered by start_time, then id
        """
        return self.order_by("start_time", "id")
    
    def overlapping(self, start, end):
        """
        Find events that overlap with the given time window.
        
        Args:
            start: Start of the time window (timezone-aware datetime)
            end: End of the time window (timezone-aware datetime)
            
        Returns:
            QuerySet: Events that overlap with the time window
            
        Raises:
            ValidationError: If start >= end or datetimes are not timezone-aware
        """
        # Validate inputs
        if start >= end:
            raise ValidationError("Start time must be before end time")
        
        if not (start.tzinfo and end.tzinfo):
            raise ValidationError("Start and end times must be timezone-aware")
        
        # Ensure both datetimes are in UTC for consistent comparison
        from datetime import timezone as dt_timezone
        start_utc = start.astimezone(dt_timezone.utc)
        end_utc = end.astimezone(dt_timezone.utc)
        
        # Use standard overlap pattern: start < query_end && end > query_start
        return self.filter(
            start_time__lt=end_utc,
            end_time__gt=start_utc
        )


class EventManager(BaseManager.from_queryset(EventQuerySet)):
    """
    Custom manager for Event model.
    
    Provides access to all EventQuerySet methods through the default manager.
    """
    pass
