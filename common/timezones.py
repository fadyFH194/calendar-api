"""
Timezone utilities for consistent datetime handling across the application.

Provides functions for parsing timezone strings, converting between timezones,
and normalizing all-day events to UTC ranges.
"""

from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo
from typing import Tuple


def parse_tz(tz_str: str) -> ZoneInfo:
    """
    Parse a timezone string and return a ZoneInfo object.
    
    Args:
        tz_str: IANA timezone string (e.g., 'America/Los_Angeles')
        
    Returns:
        ZoneInfo: The parsed timezone object
        
    Raises:
        ValueError: If the timezone string is invalid
        
    Examples:
        >>> parse_tz('America/Los_Angeles')
        zoneinfo.ZoneInfo(key='America/Los_Angeles')
        >>> parse_tz('UTC')
        zoneinfo.ZoneInfo(key='UTC')
        >>> parse_tz('invalid')
        Traceback (most recent recent call last):
        ...
        ValueError: Invalid timezone: 'invalid'. Use IANA timezone names like 'America/Los_Angeles'.
    """
    try:
        return ZoneInfo(tz_str)
    except (ValueError, OSError) as e:
        raise ValueError(f"Invalid timezone: '{tz_str}'. Use IANA timezone names like 'America/Los_Angeles'.") from e


def to_utc(dt: datetime) -> datetime:
    """
    Convert a timezone-aware datetime to UTC.
    
    Args:
        dt: Timezone-aware datetime to convert
        
    Returns:
        datetime: The datetime converted to UTC
        
    Raises:
        ValueError: If the datetime is naive (not timezone-aware)
        
    Examples:
        >>> from datetime import datetime
        >>> from zoneinfo import ZoneInfo
        >>> la_tz = ZoneInfo('America/Los_Angeles')
        >>> dt = datetime(2025, 1, 1, 12, 0, 0, tzinfo=la_tz)
        >>> to_utc(dt)
        datetime.datetime(2025, 1, 1, 20, 0, tzinfo=zoneinfo.ZoneInfo(key='UTC'))
        >>> to_utc(datetime(2025, 1, 1, 12, 0, 0))
        Traceback (most recent call last):
        ...
        ValueError: Datetime must be timezone-aware
    """
    if dt.tzinfo is None:
        raise ValueError("Datetime must be timezone-aware")
    
    return dt.astimezone(ZoneInfo('UTC'))


def to_tz(dt: datetime, tz: ZoneInfo) -> datetime:
    """
    Convert a datetime to the specified timezone.
    
    Args:
        dt: Datetime to convert (timezone-aware or naive)
        tz: Target timezone
        
    Returns:
        datetime: The datetime converted to the target timezone
        
    Examples:
        >>> from datetime import datetime
        >>> from zoneinfo import ZoneInfo
        >>> utc_dt = datetime(2025, 1, 1, 20, 0, 0, tzinfo=ZoneInfo('UTC'))
        >>> la_tz = ZoneInfo('America/Los_Angeles')
        >>> to_tz(utc_dt, la_tz)
        datetime.datetime(2025, 1, 1, 12, 0, tzinfo=zoneinfo.ZoneInfo(key='America/Los_Angeles'))
    """
    if dt.tzinfo is None:
        # Assume naive datetime is in UTC
        dt = dt.replace(tzinfo=ZoneInfo('UTC'))
    
    return dt.astimezone(tz)


def normalize_all_day(local_date: date, tz: ZoneInfo) -> Tuple[datetime, datetime]:
    """
    Convert a local date to UTC start/end times for an all-day event.
    
    Uses end-exclusive semantics: [start, end) where start = 00:00:00 local,
    end = 00:00:00 of the next day local, both converted to UTC.
    
    Args:
        local_date: Local date for the all-day event
        tz: Timezone for the local date
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) tuple
        
    Examples:
        >>> from datetime import date
        >>> from zoneinfo import ZoneInfo
        >>> la_tz = ZoneInfo('America/Los_Angeles')
        >>> start, end = normalize_all_day(date(2025, 1, 1), la_tz)
        >>> start
        datetime.datetime(2025, 1, 1, 8, 0, tzinfo=zoneinfo.ZoneInfo(key='UTC'))
        >>> end
        datetime.datetime(2025, 1, 2, 8, 0, tzinfo=zoneinfo.ZoneInfo(key='UTC'))
        
        >>> utc_tz = ZoneInfo('UTC')
        >>> start, end = normalize_all_day(date(2025, 1, 1), utc_tz)
        >>> start
        datetime.datetime(2025, 1, 1, 0, 0, tzinfo=zoneinfo.ZoneInfo(key='UTC'))
        >>> end
        datetime.datetime(2025, 1, 2, 0, 0, tzinfo=zoneinfo.ZoneInfo(key='UTC'))
    """
    # Start of day in local timezone
    start_local = datetime.combine(local_date, time.min).replace(tzinfo=tz)
    # Start of next day in local timezone (end-exclusive)
    next_day = local_date + timedelta(days=1)
    end_local = datetime.combine(next_day, time.min).replace(tzinfo=tz)
    
    # Convert both to UTC
    start_utc = to_utc(start_local)
    end_utc = to_utc(end_local)
    
    return start_utc, end_utc


def day_range(local_date: date, tz: ZoneInfo) -> Tuple[datetime, datetime]:
    """
    Get UTC start/end times for a day view.
    
    Args:
        local_date: Local date for the day
        tz: Timezone for the local date
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) for the day
    """
    return normalize_all_day(local_date, tz)


def week_range(local_date: date, tz: ZoneInfo) -> Tuple[datetime, datetime]:
    """
    Get UTC start/end times for a week view.
    
    Args:
        local_date: Local date within the week
        tz: Timezone for the local date
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) for the week
    """
    # Get start of week (Monday)
    days_since_monday = local_date.weekday()
    week_start = local_date - timedelta(days=days_since_monday)
    
    # Get end of week (Sunday)
    week_end = week_start + timedelta(days=7)
    
    # Convert to UTC
    start_local = datetime.combine(week_start, time.min).replace(tzinfo=tz)
    end_local = datetime.combine(week_end, time.min).replace(tzinfo=tz)
    
    return to_utc(start_local), to_utc(end_local)


def month_range(year: int, month: int, tz: ZoneInfo) -> Tuple[datetime, datetime]:
    """
    Get UTC start/end times for a month view.
    
    Args:
        year: Year
        month: Month (1-12)
        tz: Timezone for the local date
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) for the month
    """
    # First day of month
    month_start = date(year, month, 1)
    
    # First day of next month
    if month == 12:
        next_month_start = date(year + 1, 1, 1)
    else:
        next_month_start = date(year, month + 1, 1)
    
    # Convert to UTC
    start_local = datetime.combine(month_start, time.min).replace(tzinfo=tz)
    end_local = datetime.combine(next_month_start, time.min).replace(tzinfo=tz)
    
    return to_utc(start_local), to_utc(end_local)
