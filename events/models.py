"""
Event models for the events app.

This module provides backward compatibility by importing models from the new modular structure.
The actual model implementations are now in the models/ package for better organization.
"""

# Import all models from the new modular structure
from .models import (
    # Enums
    InviteStatus,
    RecurrenceFrequency,
    EventExceptionType,
    # Core models
    Event,
    # Invitation models
    Invitation,
    EventAttendee,
    # Recurrence models
    RecurrenceRule,
    EventSeries,
    EventException,
)

# Maintain backward compatibility
__all__ = [
    # Enums
    'InviteStatus',
    'RecurrenceFrequency',
    'EventExceptionType',
    # Core models
    'Event',
    # Invitation models
    'Invitation',
    'EventAttendee',
    # Recurrence models
    'RecurrenceRule',
    'EventSeries',
    'EventException',
]