"""
Recurrence models for Level 3 functionality.

Handles recurring event series, recurrence rules, and exceptions.
"""

import uuid
from django.db import models
from django.core.exceptions import ValidationError
from .base import BaseEventModel
from ..managers import RecurrenceRuleManager, EventSeriesManager, EventExceptionManager


class RecurrenceFrequency(models.TextChoices):
    """Frequency choices for recurrence rules."""
    DAILY = "DAILY", "Daily"
    WEEKLY = "WEEKLY", "Weekly"
    MONTHLY = "MONTHLY", "Monthly"
    YEARLY = "YEARLY", "Yearly"


class RecurrenceRule(BaseEventModel):
    """
    RFC 5545-inspired minimal recurrence rule definition.
    
    Defines how often an event should repeat with optional constraints
    on count, end date, and specific weekdays.
    """
    
    # Override id field to use uuid.uuid4 as default
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    freq = models.CharField(
        max_length=8,
        choices=RecurrenceFrequency.choices,
        help_text="Frequency of recurrence"
    )
    
    interval = models.PositiveSmallIntegerField(
        default=1,
        help_text="Interval between occurrences (e.g., every 2 weeks)"
    )
    
    byweekday = models.CharField(
        max_length=20,
        null=True,
        blank=True,
        help_text="Comma-separated weekdays (MO,TU,WE,TH,FR,SA,SU)"
    )
    
    count = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Number of occurrences (null = infinite)"
    )
    
    until = models.DateTimeField(
        null=True,
        blank=True,
        help_text="End date for recurrence (UTC, null = infinite)"
    )
    
    wkst = models.SmallIntegerField(
        default=0,
        help_text="Week start day (0=Monday, 6=Sunday)"
    )
    
    objects = RecurrenceRuleManager()
    
    class Meta:
        db_table = "events_recurrencerule"
        indexes = [
            models.Index(fields=["freq", "interval"], name="idx_recurrence_freq_interval"),
            models.Index(fields=["until"], name="idx_recurrence_until"),
        ]
        verbose_name = "Recurrence Rule"
        verbose_name_plural = "Recurrence Rules"
    
    def __str__(self):
        return f"{self.freq} every {self.interval} (until: {self.until or '∞'})"
    
    def clean(self):
        """Validate recurrence rule data."""
        super().clean()
        
        # Validate interval
        if self.interval < 1:
            raise ValidationError("Interval must be at least 1")
        
        # Validate count and until mutual exclusivity
        if self.count is not None and self.until is not None:
            raise ValidationError("Cannot specify both count and until")
        
        # Validate wkst range
        if self.wkst < 0 or self.wkst > 6:
            raise ValidationError("Week start must be between 0 (Monday) and 6 (Sunday)")
        
        # Validate byweekday format
        if self.byweekday:
            valid_days = {"MO", "TU", "WE", "TH", "FR", "SA", "SU"}
            days = [day.strip() for day in self.byweekday.split(",")]
            invalid_days = [day for day in days if day not in valid_days]
            if invalid_days:
                raise ValidationError(f"Invalid weekdays: {', '.join(invalid_days)}")


class EventSeries(BaseEventModel):
    """
    Recurring event series with master event as single source of truth.
    
    The master event defines the base title, description, start/end times,
    and all-day status. The recurrence rule defines how often it repeats.
    """
    
    # Override id field to use uuid.uuid4 as default
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    owner = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="event_series",
        db_index=True,
        help_text="Owner of the event series"
    )
    
    master_event = models.OneToOneField(
        "events.Event",
        on_delete=models.CASCADE,
        related_name="event_series",
        help_text="Master event defining base properties"
    )
    
    rule = models.ForeignKey(
        "events.RecurrenceRule",
        on_delete=models.CASCADE,
        related_name="event_series",
        help_text="Recurrence rule for this series"
    )
    
    objects = EventSeriesManager()
    
    class Meta:
        db_table = "events_eventseries"
        constraints = [
            models.UniqueConstraint(
                fields=["master_event"],
                name="uniq_series_master_event",
                violation_error_message="An event can only belong to one series"
            )
        ]
        indexes = [
            models.Index(fields=["owner", "id"], name="idx_series_owner_id"),
        ]
        verbose_name = "Event Series"
        verbose_name_plural = "Event Series"
    
    def __str__(self):
        return f"Series: {self.master_event.title} ({self.rule.freq})"


class EventExceptionType(models.TextChoices):
    """Exception types for recurring events."""
    CANCEL = "CANCEL", "Cancel"
    MODIFY = "MODIFY", "Modify"


class EventException(BaseEventModel):
    """
    Exception for a specific occurrence in a recurring event series.
    
    Maps a specific occurrence start time to either a cancellation
    or a modified event instance.
    """
    
    # Override id field to use uuid.uuid4 as default
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    series = models.ForeignKey(
        "events.EventSeries",
        on_delete=models.CASCADE,
        related_name="exceptions",
        help_text="Event series this exception belongs to"
    )
    
    occurrence_start = models.DateTimeField(
        help_text="Start time of the occurrence to modify/cancel (UTC)"
    )
    
    type = models.CharField(
        max_length=8,
        choices=EventExceptionType.choices,
        help_text="Type of exception"
    )
    
    modified_event = models.ForeignKey(
        "events.Event",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="exception_modifications",
        help_text="Modified event instance (only for MODIFY type)"
    )
    
    objects = EventExceptionManager()
    
    class Meta:
        db_table = "events_eventexception"
        constraints = [
            models.UniqueConstraint(
                fields=["series", "occurrence_start"],
                name="uniq_exception_series_start",
                violation_error_message="Only one exception per occurrence"
            )
        ]
        indexes = [
            models.Index(fields=["series", "occurrence_start"], name="idx_exception_series_start"),
        ]
        verbose_name = "Event Exception"
        verbose_name_plural = "Event Exceptions"
    
    def __str__(self):
        return f"Exception: {self.type} at {self.occurrence_start}"
    
    def clean(self):
        """Validate exception data."""
        super().clean()
        
        # MODIFY type must have modified_event
        if self.type == EventExceptionType.MODIFY and not self.modified_event:
            raise ValidationError("MODIFY type requires a modified_event")
        
        # CANCEL type should not have modified_event
        if self.type == EventExceptionType.CANCEL and self.modified_event:
            raise ValidationError("CANCEL type cannot have a modified_event")
