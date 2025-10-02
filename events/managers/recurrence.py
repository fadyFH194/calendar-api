"""
Recurrence managers and querysets.

Handles L3 recurrence functionality including series, rules, and exceptions.
"""

from django.db import models
from django.utils import timezone
from .base import BaseQuerySet, BaseManager


class RecurrenceRuleQuerySet(BaseQuerySet):
    """
    Custom QuerySet for RecurrenceRule model.
    """
    
    def by_frequency(self, freq):
        """Filter by frequency."""
        return self.filter(freq=freq)
    
    def active(self):
        """Filter active rules (not expired)."""
        now = timezone.now()
        return self.filter(
            models.Q(until__isnull=True) | models.Q(until__gt=now)
        )


class RecurrenceRuleManager(BaseManager.from_queryset(RecurrenceRuleQuerySet)):
    """
    Custom manager for RecurrenceRule model.
    """
    pass


class EventSeriesQuerySet(BaseQuerySet):
    """
    Custom QuerySet for EventSeries model.
    """
    
    def for_owner(self, owner_id):
        """Filter by owner."""
        return self.filter(owner_id=owner_id)
    
    def with_master_event(self):
        """Prefetch master event."""
        return self.select_related('master_event')
    
    def with_rule(self):
        """Prefetch recurrence rule."""
        return self.select_related('rule')


class EventSeriesManager(BaseManager.from_queryset(EventSeriesQuerySet)):
    """
    Custom manager for EventSeries model.
    """
    pass


class EventExceptionQuerySet(BaseQuerySet):
    """
    Custom QuerySet for EventException model.
    """
    
    def for_series(self, series_id):
        """Filter by series."""
        return self.filter(series_id=series_id)
    
    def by_type(self, exception_type):
        """Filter by exception type."""
        return self.filter(type=exception_type)
    
    def for_occurrence(self, occurrence_start):
        """Filter by occurrence start time."""
        return self.filter(occurrence_start=occurrence_start)


class EventExceptionManager(BaseManager.from_queryset(EventExceptionQuerySet)):
    """
    Custom manager for EventException model.
    """
    pass
