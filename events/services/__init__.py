"""
Services package for the events app.

Provides modular service components for event management, invitations, and recurrence.
"""

# Import base classes
from .base import BaseEventService

# Import event services
from .events import (
    EventService,
    create_event,
    update_event,
    delete_event,
    list_events
)

# Import invitation services
from .invitations import (
    InvitationService,
    send_invitations,
    respond_to_invitation,
    list_invitations_for_user,
    list_event_attendees
)

# Import recurrence services
from .recurrence import (
    RecurrenceService,
    create_event_series,
    compute_occurrences,
    list_series_instances,
    list_user_instances,
    create_exception,
    split_series_this_and_future,
    delete_series
)

__all__ = [
    # Base classes
    'BaseEventService',
    # Event services
    'EventService',
    'create_event',
    'update_event',
    'delete_event',
    'list_events',
    # Invitation services
    'InvitationService',
    'send_invitations',
    'respond_to_invitation',
    'list_invitations_for_user',
    'list_event_attendees',
    # Recurrence services
    'RecurrenceService',
    'create_event_series',
    'compute_occurrences',
    'list_series_instances',
    'list_user_instances',
    'create_exception',
    'split_series_this_and_future',
    'delete_series',
]
