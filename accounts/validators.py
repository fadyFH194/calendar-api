"""
Timezone validation utilities for the accounts app.

Provides strict IANA timezone validation to prevent DST and abbreviation bugs.
"""

from zoneinfo import available_timezones
from django.core.exceptions import ValidationError


def validate_timezone(value):
    """
    Validate that the timezone is a canonical IANA timezone name.
    
    Args:
        value (str): The timezone string to validate
        
    Raises:
        ValidationError: If the timezone is not a valid IANA timezone
        
    Note:
        Only accepts canonical IANA names (e.g., 'America/Los_Angeles')
        Rejects abbreviations like 'PST' to prevent DST confusion.
    """
    if value not in available_timezones():
        raise ValidationError(
            f'"{value}" is not a valid IANA timezone. '
            f'Use canonical names like "America/Los_Angeles" instead of abbreviations like "PST".'
        )
