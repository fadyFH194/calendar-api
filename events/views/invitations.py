"""
Invitation-related API views.

Handles sending invitations, listing received invitations, and responding to invitations.
"""

from rest_framework import status
from rest_framework.response import Response
from django.shortcuts import get_object_or_404

from .base import BaseEventAPIView, BasePaginatedAPIView
from ..models import Invitation
from ..serializers import (
    InvitationSerializer, 
    InvitationCreateSerializer, 
    InvitationRespondSerializer
)
from ..services import (
    send_invitations,
    respond_to_invitation,
    list_invitations_for_user
)


class EventInviteView(BaseEventAPIView):
    """
    Send invitations to users for an event.
    
    POST /api/events/{event_id}/invite/
    """
    
    def post(self, request, event_id):
        """Send invitations to users for an event."""
        from ..models import Event
        
        # Get event and verify ownership
        event = get_object_or_404(Event, id=event_id, owner=request.user)
        
        # Validate request data
        serializer = InvitationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Send invitations
        result = send_invitations(
            event=event,
            actor=request.user,
            invitee_ids=serializer.validated_data.get('invitee_ids'),
            invitee_emails=serializer.validated_data.get('invitee_emails')
        )
        
        return Response(result, status=status.HTTP_200_OK)


class InvitationsListView(BasePaginatedAPIView):
    """
    List invitations received by the current user.
    
    GET /api/invitations/
    """
    
    def get(self, request):
        """List invitations for the current user."""
        try:
            status_filter = request.query_params.get('status')
            
            # Get invitations
            invitations = list_invitations_for_user(
                user=request.user,
                status=status_filter
            )
            
            # Serialize without pagination for now
            serializer = InvitationSerializer(invitations, many=True)
            return Response(serializer.data)
        except Exception as e:
            print(f"Error in InvitationsListView: {e}")
            import traceback
            traceback.print_exc()
            return Response(
                {"error": {"type": "InternalServerError", "detail": str(e)}},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class InvitationRespondView(BaseEventAPIView):
    """
    Respond to an invitation.
    
    POST /api/invitations/{invitation_id}/respond/
    """
    
    def post(self, request, pk):
        """Respond to an invitation."""
        # Get invitation and verify invitee
        invitation = get_object_or_404(Invitation, id=pk, invitee=request.user)
        
        # Validate request data
        serializer = InvitationRespondSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Respond to invitation
        updated_invitation = respond_to_invitation(
            invitation=invitation,
            actor=request.user,
            status=serializer.validated_data['status']
        )
        
        # Return updated invitation
        response_serializer = InvitationSerializer(updated_invitation)
        return Response(response_serializer.data, status=status.HTTP_200_OK)
