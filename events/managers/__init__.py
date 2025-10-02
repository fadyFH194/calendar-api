"""
Managers package for the events app.

Provides modular manager components for event queries, invitations, and recurrence.
"""

# Import all managers for easy access
from .events import EventManager, EventQuerySet
from .invitations import (
    InvitationManager, InvitationQuerySet,
    EventAttendeeManager, EventAttendeeQuerySet
)
from .recurrence import (
    RecurrenceRuleManager, RecurrenceRuleQuerySet,
    EventSeriesManager, EventSeriesQuerySet,
    EventExceptionManager, EventExceptionQuerySet
)

__all__ = [
    # Event managers
    'EventManager',
    'EventQuerySet',
    # Invitation managers
    'InvitationManager',
    'InvitationQuerySet',
    'EventAttendeeManager',
    'EventAttendeeQuerySet',
    # Recurrence managers
    'RecurrenceRuleManager',
    'RecurrenceRuleQuerySet',
    'EventSeriesManager',
    'EventSeriesQuerySet',
    'EventExceptionManager',
    'EventExceptionQuerySet',
]
