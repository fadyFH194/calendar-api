"""
URL configuration for gcal project.

Defines URL patterns for the gcal application including API endpoints and health check.
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework.authtoken.views import obtain_auth_token
from .health import health_check
from events.views import (
    EventViewSet, me_view,
    EventInviteView, InvitationsListView, InvitationRespondView, EventAttendeesView, MyEventsView,
    SeriesCreateView, SeriesDetailView, SeriesInstancesView, 
    SeriesExceptionsView, SeriesSplitView, SeriesDeleteView, AllInstancesView
)

# Create DRF router for API endpoints
router = DefaultRouter()
router.register(r'events', EventViewSet, basename='event')

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz/", health_check, name="health_check"),
    
    # API endpoints
    path("api/", include(router.urls)),
    path("api/me/", me_view, name="api-me"),
    path("api/auth/token/", obtain_auth_token, name="api-token"),
    
    # Invitation endpoints
    path("api/events/<uuid:event_id>/invite/", EventInviteView.as_view(), name="event-invite"),
    path("api/invitations/", InvitationsListView.as_view(), name="invitations-list"),
    path("api/invitations/<uuid:pk>/respond/", InvitationRespondView.as_view(), name="invitation-respond"),
    path("api/events/<uuid:event_id>/attendees/", EventAttendeesView.as_view(), name="event-attendees"),
    path("api/events/my/", MyEventsView.as_view(), name="my-events"),
    
    # L3 Recurrence endpoints
    path("api/series/", SeriesCreateView.as_view(), name="series-create"),
    path("api/series/<uuid:series_id>/", SeriesDetailView.as_view(), name="series-detail"),
    path("api/series/<uuid:series_id>/instances/", SeriesInstancesView.as_view(), name="series-instances"),
    path("api/series/<uuid:series_id>/exceptions/", SeriesExceptionsView.as_view(), name="series-exceptions"),
    path("api/series/<uuid:series_id>/split/", SeriesSplitView.as_view(), name="series-split"),
    path("api/series/<uuid:series_id>/delete/", SeriesDeleteView.as_view(), name="series-delete"),
    path("api/instances/", AllInstancesView.as_view(), name="all-instances"),
]
