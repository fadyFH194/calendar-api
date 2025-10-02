"""
Date range utilities for event queries.

Provides functions to generate UTC time ranges for common calendar periods
based on user timezones.
"""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Tuple
from common.timezones import normalize_all_day


def day_range(local_date: date, user_tz: ZoneInfo) -> Tuple[datetime, datetime]:
    """
    Generate UTC start/end times for a full day in the user's timezone.
    
    Args:
        local_date: Date in the user's timezone
        user_tz: User's timezone
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) for the full day
        
    Examples:
        >>> from datetime import date
        >>> from zoneinfo import ZoneInfo
        >>> la_tz = ZoneInfo('America/Los_Angeles')
        >>> start, end = day_range(date(2025, 1, 1), la_tz)
        >>> start
        datetime.datetime(2025, 1, 1, 8, 0, tzinfo=datetime.timezone.utc)
        >>> end
        datetime.datetime(2025, 1, 2, 7, 59, 59, 999999, tzinfo=datetime.timezone.utc)
    """
    return normalize_all_day(local_date, user_tz)


def week_range(anchor_local_date: date, user_tz: ZoneInfo, week_starts_on: int = 0) -> Tuple[datetime, datetime]:
    """
    Generate UTC start/end times for a week containing the anchor date.
    
    Args:
        anchor_local_date: Any date within the desired week
        user_tz: User's timezone
        week_starts_on: Day of week that starts the week (0=Monday, 6=Sunday)
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) for the full week
        
    Examples:
        >>> from datetime import date
        >>> from zoneinfo import ZoneInfo
        >>> la_tz = ZoneInfo('America/Los_Angeles')
        >>> # Week starting Monday, Jan 6, 2025
        >>> start, end = week_range(date(2025, 1, 8), la_tz, week_starts_on=0)
        >>> start
        datetime.datetime(2025, 1, 6, 8, 0, tzinfo=datetime.timezone.utc)
        >>> end
        datetime.datetime(2025, 1, 13, 7, 59, 59, 999999, tzinfo=datetime.timezone.utc)
    """
    # Calculate days since start of week
    days_since_start = (anchor_local_date.weekday() - week_starts_on) % 7
    
    # Get start of week
    week_start = anchor_local_date - timedelta(days=days_since_start)
    
    # Get end of week (6 days later)
    week_end = week_start + timedelta(days=6)
    
    # Convert to UTC ranges
    start_utc, _ = normalize_all_day(week_start, user_tz)
    _, end_utc = normalize_all_day(week_end, user_tz)
    
    return start_utc, end_utc


def month_range(year: int, month: int, user_tz: ZoneInfo) -> Tuple[datetime, datetime]:
    """
    Generate UTC start/end times for a full month in the user's timezone.
    
    Args:
        year: Year of the month
        month: Month number (1-12)
        user_tz: User's timezone
        
    Returns:
        Tuple[datetime, datetime]: (start_utc, end_utc) for the full month
        
    Examples:
        >>> from zoneinfo import ZoneInfo
        >>> la_tz = ZoneInfo('America/Los_Angeles')
        >>> start, end = month_range(2025, 1, la_tz)
        >>> start
        datetime.datetime(2025, 1, 1, 8, 0, tzinfo=datetime.timezone.utc)
        >>> end
        datetime.datetime(2025, 2, 1, 7, 59, 59, 999999, tzinfo=datetime.timezone.utc)
    """
    # First day of month
    month_start = date(year, month, 1)
    
    # Last day of month
    if month == 12:
        next_month = date(year + 1, 1, 1)
    else:
        next_month = date(year, month + 1, 1)
    
    month_end = next_month - timedelta(days=1)
    
    # Convert to UTC ranges
    start_utc, _ = normalize_all_day(month_start, user_tz)
    _, end_utc = normalize_all_day(month_end, user_tz)
    
    return start_utc, end_utc
