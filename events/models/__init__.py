"""
Models package for the events app.

Provides modular model components for events, invitations, and recurrence.
All models are imported here for easy access and backward compatibility.
"""

# Import all models for easy access
from .base import InviteStatus
from .events import Event
from .invitations import Invitation, EventAttendee
from .recurrence import (
    RecurrenceFrequency, RecurrenceRule,
    EventSeries, EventExceptionType, EventException
)

# Import managers for backward compatibility
from ..managers import (
    EventManager, EventQuerySet,
    InvitationManager, InvitationQuerySet,
    EventAttendeeManager, EventAttendeeQuerySet,
    RecurrenceRuleManager, RecurrenceRuleQuerySet,
    EventSeriesManager, EventSeriesQuerySet,
    EventExceptionManager, EventExceptionQuerySet
)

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
    # Managers (for backward compatibility)
    'EventManager',
    'EventQuerySet',
    'InvitationManager',
    'InvitationQuerySet',
    'EventAttendeeManager',
    'EventAttendeeQuerySet',
    'RecurrenceRuleManager',
    'RecurrenceRuleQuerySet',
    'EventSeriesManager',
    'EventSeriesQuerySet',
    'EventExceptionManager',
    'EventExceptionQuerySet',
]
