"""
Event API views for the events app.

This module provides backward compatibility by importing all views from the new modular structure.
The actual view implementations are now in the views/ package for better organization.
"""

# Import all views from the new modular structure
from .views import (
    # Main event views
    EventViewSet,
    me_view,
    # Base classes
    BaseEventAPIView,
    BasePaginatedAPIView,
    # Invitation views
    EventInviteView,
    InvitationsListView,
    InvitationRespondView,
    # Attendee views
    EventAttendeesView,
    # My events view
    MyEventsView,
    # Recurrence views
    SeriesCreateView,
    SeriesDetailView,
    SeriesInstancesView,
    SeriesExceptionsView,
    SeriesSplitView,
    SeriesDeleteView,
    AllInstancesView
)

# Maintain backward compatibility
__all__ = [
    # Main event views
    'EventViewSet',
    'me_view',
    # Base classes
    'BaseEventAPIView',
    'BasePaginatedAPIView',
    # Invitation views
    'EventInviteView',
    'InvitationsListView',
    'InvitationRespondView',
    # Attendee views
    'EventAttendeesView',
    # My events view
    'MyEventsView',
    # Recurrence views
    'SeriesCreateView',
    'SeriesDetailView',
    'SeriesInstancesView',
    'SeriesExceptionsView',
    'SeriesSplitView',
    'SeriesDeleteView',
    'AllInstancesView',
]
