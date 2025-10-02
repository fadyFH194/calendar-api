"""
Base model classes and common enums.

Provides shared functionality and choices for all event models.
"""

from django.db import models
from django.core.exceptions import ValidationError


class InviteStatus(models.TextChoices):
    """Status choices for event invitations and attendee responses."""
    PENDING = "PENDING", "Pending"
    ACCEPTED = "ACCEPTED", "Accepted"
    DECLINED = "DECLINED", "Declined"
    MAYBE = "MAYBE", "Maybe"


class BaseEventModel(models.Model):
    """
    Abstract base model for event-related models.
    
    Provides common fields and functionality shared across event models.
    """
    
    # Common fields - subclasses should override with specific defaults
    id = models.UUIDField(
        primary_key=True,
        editable=False,
        help_text="Unique identifier"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the record was created"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When the record was last updated"
    )
    
    class Meta:
        abstract = True
    
    def clean(self):
        """Base validation that can be extended by subclasses."""
        super().clean()
    
    def save(self, *args, **kwargs):
        """Save the model."""
        # Let subclasses handle their own validation
        super().save(*args, **kwargs)
