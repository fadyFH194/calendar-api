"""
Custom user model with UUID primary key, unique email, and IANA timezone validation.

Extends AbstractUser to maintain admin compatibility while adding security and scalability features.
"""

import uuid
from django.contrib.auth.models import AbstractUser
from django.db import models
from .validators import validate_timezone


class User(AbstractUser):
    """
    Custom user model with enhanced security and scalability.
    
    Features:
    - UUID primary key for non-guessable identifiers
    - Unique email field with database index for fast lookups
    - IANA timezone validation to prevent DST/abbreviation bugs
    - Maintains username field for admin login simplicity
    """
    
    # UUID primary key for non-guessable identifiers and better security
    id = models.UUIDField(
        primary_key=True, 
        default=uuid.uuid4, 
        editable=False,
        help_text="Unique identifier for the user"
    )
    
    # Email as the primary identifier with unique constraint and index
    email = models.EmailField(
        unique=True,
        db_index=True,
        help_text="User's email address (required and unique)"
    )
    
    # Timezone with strict IANA validation
    timezone = models.CharField(
        max_length=64,
        default="UTC",
        validators=[validate_timezone],
        help_text="IANA timezone name (e.g., 'America/Los_Angeles')"
    )
    
    # Override REQUIRED_FIELDS to make email required instead of username
    REQUIRED_FIELDS = ["email"]
    
    def __str__(self):
        """String representation of the user."""
        return f"{self.email or self.username}"
    
    class Meta:
        # Add database index on email for fast lookups
        indexes = [
            models.Index(fields=["email"]),
        ]
        verbose_name = "User"
        verbose_name_plural = "Users"