"""
Views package for the events app.

Provides modular view components for event management, invitations, attendees, and recurrence.
"""

# Import main event views
from .events import EventViewSet, me_view

# Import new modular views
from .base import BaseEventAPIView, BasePaginatedAPIView
from .invitations import (
    EventInviteView,
    InvitationsListView, 
    InvitationRespondView
)
from .attendees import EventAttendeesView
from .my_events import MyEventsView
from .recurrence import (
    SeriesCreateView,
    SeriesDetailView,
    SeriesInstancesView,
    SeriesExceptionsView,
    SeriesSplitView,
    SeriesDeleteView,
    AllInstancesView
)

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
