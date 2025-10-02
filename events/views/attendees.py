"""
Attendee-related API views.

Handles listing event attendees and managing attendee information.
"""

from rest_framework import status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .base import BasePaginatedAPIView
from ..models import Event
from ..serializers import EventAttendeeSerializer
from ..services import list_event_attendees
from ..exceptions import NotOwnerError


class EventAttendeesView(BasePaginatedAPIView):
    """
    List attendees for an event.
    
    GET /api/events/{event_id}/attendees/
    """
    
    def get(self, request, event_id):
        """List attendees for an event."""
        try:
            # Get event
            event = get_object_or_404(Event, id=event_id)
            
            # Get attendees (service handles authorization)
            attendees = list_event_attendees(event=event, actor=request.user)
            
            # Serialize without pagination for now
            serializer = EventAttendeeSerializer(attendees, many=True)
            return Response(serializer.data)
        except NotOwnerError:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": "Only event owner or attendees can view attendee list"}},
                status=status.HTTP_403_FORBIDDEN
            )
        except Exception as e:
            print(f"Error in EventAttendeesView: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {"error": {"type": "InternalServerError", "detail": str(e)}},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
