"""
Test factories for creating test data.

Provides hand-rolled factory functions for creating users and events
with sensible defaults and proper timezone handling.
"""

from datetime import date, datetime, timedelta
from django.contrib.auth import get_user_model
from django.utils import timezone
from events.models import Event
from common.timezones import parse_tz, normalize_all_day

User = get_user_model()


def make_user(email="u@example.com", password="pass", timezone="America/Los_Angeles", **kwargs):
    """
    Create a test user with sensible defaults.
    
    Args:
        email: User email address
        password: User password
        timezone: User timezone (IANA string)
        **kwargs: Additional user fields
        
    Returns:
        User: Created user instance
    """
    defaults = {
        'username': email,
        'email': email,
        'timezone': timezone,
        'is_active': True,
    }
    defaults.update(kwargs)
    
    user = User.objects.create_user(**defaults)
    user.set_password(password)
    user.save()
    return user


def make_event(owner, title="Event", start=None, end=None, is_all_day=False, event_date=None, **kwargs):
    """
    Create a test event with proper timezone handling.
    
    Args:
        owner: User who owns the event
        title: Event title
        start: Start datetime (timezone-aware)
        end: End datetime (timezone-aware)
        is_all_day: Whether this is an all-day event
        event_date: Date for all-day events (YYYY-MM-DD string or date object)
        **kwargs: Additional event fields
        
    Returns:
        Event: Created event instance
    """
    defaults = {
        'owner': owner,
        'title': title,
        'is_all_day': is_all_day,
    }
    defaults.update(kwargs)
    
    # Remove date field as it's not stored in the model
    defaults.pop('date', None)
    
    if is_all_day and event_date:
        # Handle all-day events with date conversion
        if isinstance(event_date, str):
            parsed_date = date.fromisoformat(event_date)
        else:
            parsed_date = event_date
        
        # Get user timezone
        try:
            user_tz = parse_tz(owner.timezone)
        except ValueError:
            user_tz = parse_tz('UTC')
        
        # Convert to UTC start/end times
        start_utc, end_utc = normalize_all_day(parsed_date, user_tz)
        defaults['start_time'] = start_utc
        defaults['end_time'] = end_utc
        
    elif start and end:
        # Handle timed events
        defaults['start_time'] = start
        defaults['end_time'] = end
        
    else:
        # Default 1-hour window from now
        now = timezone.now()
        defaults['start_time'] = now
        defaults['end_time'] = now + timedelta(hours=1)
    
    return Event.objects.create(**defaults)