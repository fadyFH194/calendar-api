"""
Base services for common functionality.

Provides base classes and common validation logic shared across services.
"""

from datetime import datetime
from typing import Union
from uuid import UUID
from django.db import transaction
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from ..exceptions import NotOwnerError, BadRangeError
from common.timezones import to_utc

User = get_user_model()


class BaseEventService:
    """
    Base service class for event-related operations.
    
    Provides common validation and error handling logic.
    """
    
    @staticmethod
    def validate_owner(instance, actor: User, operation: str = "access"):
        """Validate that the actor is the owner of the instance."""
        if hasattr(instance, 'owner') and instance.owner != actor:
            raise NotOwnerError(f"Only the {operation} can {operation} this resource")
    
    @staticmethod
    def validate_time_range(start: datetime, end: datetime):
        """Validate that start is before end."""
        if start >= end:
            raise BadRangeError("Start time must be before end time")
    
    @staticmethod
    def validate_timezone_aware(dt: datetime, field_name: str):
        """Validate that datetime is timezone-aware."""
        if not dt.tzinfo:
            raise ValidationError(f"{field_name} must be timezone-aware")
    
    @staticmethod
    def get_user_timezone(user: User):
        """Get user timezone or default to UTC."""
        from common.timezones import parse_tz
        try:
            return parse_tz(user.timezone)
        except ValueError:
            return parse_tz('UTC')
