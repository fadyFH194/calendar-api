"""
Core Event model for Level 1 functionality.

Handles basic event management with UTC storage and efficient overlap queries.
"""

import uuid
from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q, F
from .base import BaseEventModel
from ..managers import EventManager


class Event(BaseEventModel):
    """
    Event model with UTC storage and efficient overlap queries.
    
    Features:
    - UUID primary key for non-guessable identifiers
    - Owner scoping for multi-tenant isolation
    - UTC storage for consistent timezone handling
    - Database constraints and indexes for performance
    """
    
    # Override id field to use uuid.uuid4 as default
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
        help_text="Unique identifier for the event"
    )
    
    # Owner relationship with cascade delete and index for performance
    owner = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="events",
        db_index=True,
        help_text="User who owns this event"
    )
    
    # Event details
    title = models.CharField(
        max_length=200,
        help_text="Event title (required)"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Event description (optional)"
    )
    
    # Time fields
    is_all_day = models.BooleanField(
        default=False,
        help_text="Whether this is an all-day event"
    )
    
    start_time = models.DateTimeField(
        help_text="Event start time (timezone-aware, stored in UTC)"
    )
    
    end_time = models.DateTimeField(
        help_text="Event end time (timezone-aware, stored in UTC)"
    )
    
    # Custom manager
    objects = EventManager()
    
    def clean(self):
        """
        Validate event data and ensure timezone awareness.
        
        Raises:
            ValidationError: If validation fails
        """
        super().clean()
        
        # Trim string fields
        if self.title:
            self.title = self.title.strip()
        if self.description:
            self.description = self.description.strip()
        
        # Validate timezone awareness
        if self.start_time and not self.start_time.tzinfo:
            raise ValidationError("start_time must be timezone-aware")
        
        if self.end_time and not self.end_time.tzinfo:
            raise ValidationError("end_time must be timezone-aware")
        
        # Validate end time is after start time
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError("end_time must be after start_time")
    
    def save(self, *args, **kwargs):
        """Save the event with validation."""
        self.full_clean()
        super().save(*args, **kwargs)
    
    def __str__(self):
        """String representation of the event."""
        return f"{self.title} @ {self.start_time.isoformat()} ({self.owner.email})"
    
    class Meta:
        # Ordering for consistent query results
        ordering = ("start_time", "id")
        
        # Database constraints
        constraints = [
            models.CheckConstraint(
                check=Q(end_time__gt=F("start_time")),
                name="event_end_after_start"
            )
        ]
        
        # Database indexes for performance
        indexes = [
            models.Index(
                fields=["owner", "start_time"],
                name="idx_event_owner_start"
            )
        ]
        
        verbose_name = "Event"
        verbose_name_plural = "Events"
