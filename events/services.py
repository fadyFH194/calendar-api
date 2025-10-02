"""
Event services for the events app.

This module provides backward compatibility by importing all services from the new modular structure.
The actual service implementations are now in the services/ package for better organization.
"""

# Import all services from the new modular structure
from .services import (
    # Base classes
    BaseEventService,
    # Event services
    EventService,
    create_event,
    update_event,
    delete_event,
    list_events,
    # Invitation services
    InvitationService,
    send_invitations,
    respond_to_invitation,
    list_invitations_for_user,
    list_event_attendees,
    # Recurrence services
    RecurrenceService,
    create_event_series,
    compute_occurrences,
    list_series_instances,
    list_user_instances,
    create_exception,
    split_series_this_and_future,
    delete_series
)

# Maintain backward compatibility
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