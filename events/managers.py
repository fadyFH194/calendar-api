"""
Event managers and querysets for efficient event queries.

This module provides backward compatibility by importing managers from the new modular structure.
The actual manager implementations are now in the managers/ package for better organization.
"""

# Import managers from the new modular structure
from .managers import (
    EventManager, EventQuerySet,
    InvitationManager, InvitationQuerySet,
    EventAttendeeManager, EventAttendeeQuerySet,
    RecurrenceRuleManager, RecurrenceRuleQuerySet,
    EventSeriesManager, EventSeriesQuerySet,
    EventExceptionManager, EventExceptionQuerySet
)

# Maintain backward compatibility
__all__ = [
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