"""
Recurrence utilities for hybrid recurrence engine.

Pure helper functions with no database I/O, used by the recurrence services.
"""

import uuid
from datetime import datetime, timedelta
from typing import List, Tuple, Optional
import dateutil.rrule as rrule
from dateutil.rrule import weekday


# Weekday token mapping (RFC 5545 style)
WEEKDAY_TOKENS = {
    "MO": 0, "TU": 1, "WE": 2, "TH": 3, 
    "FR": 4, "SA": 5, "SU": 6
}


def parse_byweekday(byweekday_str: Optional[str]) -> List[int]:
    """
    Parse comma-separated weekday string into list of weekday indices.
    
    Args:
        byweekday_str: Comma-separated string like "MO,TU,WE" or None
        
    Returns:
        List of weekday indices (0=Monday, 6=Sunday)
        
    Raises:
        ValueError: If any token is invalid
    """
    if not byweekday_str:
        return []
    
    tokens = [token.strip().upper() for token in byweekday_str.split(",")]
    invalid_tokens = [token for token in tokens if token not in WEEKDAY_TOKENS]
    
    if invalid_tokens:
        raise ValueError(f"Invalid weekday tokens: {', '.join(invalid_tokens)}")
    
    return [WEEKDAY_TOKENS[token] for token in tokens]


def to_rrule_weekdays(indices: List[int]) -> List[weekday]:
    """
    Convert weekday indices to dateutil.rrule.weekday objects.
    
    Args:
        indices: List of weekday indices (0=Monday, 6=Sunday)
        
    Returns:
        List of weekday objects for use with rrule
    """
    return [weekday(i) for i in indices]


def duration_of(event) -> timedelta:
    """
    Calculate the duration of an event.
    
    Args:
        event: Event instance with start_time and end_time
        
    Returns:
        Duration as timedelta
    """
    return event.end_time - event.start_time


def make_instance_id(series_id: uuid.UUID, occurrence_start: datetime) -> uuid.UUID:
    """
    Generate deterministic UUID for an occurrence instance.
    
    Args:
        series_id: UUID of the event series
        occurrence_start: Start time of the occurrence (UTC)
        
    Returns:
        Deterministic UUIDv5 based on series_id and occurrence_start
    """
    # Convert to ISO string for deterministic hashing
    start_iso = occurrence_start.isoformat()
    
    # Use series_id as namespace and start_iso as name
    return uuid.uuid5(series_id, start_iso)


def clip_end_exclusive(
    instances: List[Tuple[datetime, datetime, ...]], 
    window_start: datetime, 
    window_end: datetime
) -> List[Tuple[datetime, datetime, ...]]:
    """
    Filter instances to only those overlapping the given window using end-exclusive semantics.
    
    Args:
        instances: List of tuples where first two elements are (start, end)
        window_start: Start of the window (inclusive)
        window_end: End of the window (exclusive)
        
    Returns:
        Filtered list of instances that overlap [window_start, window_end)
    """
    filtered = []
    for instance in instances:
        start, end = instance[0], instance[1]
        
        # Check for overlap using end-exclusive semantics
        # Instance overlaps if: instance.start < window_end AND instance.end > window_start
        if start < window_end and end > window_start:
            filtered.append(instance)
    
    return filtered


def cap_instances(instances: List, max_count: int = 1000) -> List:
    """
    Cap the number of instances to prevent abuse.
    
    Args:
        instances: List of instances
        max_count: Maximum number of instances allowed
        
    Returns:
        List of instances (possibly truncated)
        
    Raises:
        ValueError: If instances exceed max_count
    """
    if len(instances) > max_count:
        raise ValueError(f"Too many instances: {len(instances)} > {max_count}")
    
    return instances
