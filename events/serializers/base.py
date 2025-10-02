"""
Base serializers for common functionality.

Provides base classes and common validation logic shared across serializers.
"""

from datetime import datetime, date
from zoneinfo import ZoneInfo
from rest_framework import serializers
from common.timezones import parse_tz, to_utc, to_tz, normalize_all_day


class BaseEventSerializer(serializers.ModelSerializer):
    """
    Base serializer for event-related models with common timezone handling.
    
    Provides common timezone conversion and validation logic.
    """
    
    def _get_user_timezone(self) -> ZoneInfo:
        """Get user timezone from context or default to UTC."""
        request = self.context.get('request')
        if request and hasattr(request, 'user') and request.user.is_authenticated:
            try:
                return parse_tz(request.user.timezone)
            except ValueError:
                pass
        
        # Default to UTC if no user timezone available
        return ZoneInfo('UTC')
    
    def _validate_timezone_aware(self, value, field_name):
        """Validate that a datetime field is timezone-aware."""
        if value and not value.tzinfo:
            raise serializers.ValidationError(f"{field_name} must be timezone-aware")
        return value
    
    def _validate_text_field(self, value, field_name, max_length):
        """Validate and sanitize text fields."""
        if value:
            # Trim and limit length
            value = value.strip()
            if len(value) > max_length:
                # Format large numbers with commas for better readability
                formatted_length = f"{max_length:,}" if max_length >= 1000 else str(max_length)
                raise serializers.ValidationError(f"{field_name} must be {formatted_length} characters or less")
        return value
