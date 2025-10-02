"""
Domain exceptions for the events app.

Defines specific exceptions for event-related business logic violations.
"""


class NotOwnerError(Exception):
    """
    Raised when a user attempts to perform an action on an event they don't own.
    
    This exception is used in service layer functions to enforce ownership
    constraints for event operations.
    """
    pass


class BadRangeError(ValueError):
    """
    Raised when an invalid time range is provided for event operations.
    
    This exception is used when:
    - Start time is not before end time
    - Time range is empty or invalid
    - Timezone-aware datetimes are required but naive datetimes are provided
    """
    pass
