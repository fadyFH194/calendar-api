"""
Invitation and attendee managers.

Handles L2 invitation and attendee functionality including filtering and status management.
"""

from django.db import models
from .base import BaseQuerySet, BaseManager


class InvitationQuerySet(BaseQuerySet):
    """
    Custom QuerySet for Invitation model with optimized query methods.
    """
    
    def for_invitee(self, user_id):
        """
        Filter invitations by invitee.
        
        Args:
            user_id: UUID of the user to filter by
            
        Returns:
            QuerySet: Invitations for the specified user
        """
        return self.filter(invitee_id=user_id)
    
    def pending(self):
        """
        Filter invitations that are pending response.
        
        Returns:
            QuerySet: Pending invitations
        """
        return self.filter(status="PENDING")
    
    def responded(self):
        """
        Filter invitations that have been responded to.
        
        Returns:
            QuerySet: Responded invitations
        """
        return self.exclude(status="PENDING")


class InvitationManager(BaseManager.from_queryset(InvitationQuerySet)):
    """
    Custom manager for Invitation model.
    """
    pass


class EventAttendeeQuerySet(BaseQuerySet):
    """
    Custom QuerySet for EventAttendee model with optimized query methods.
    """
    
    def for_event(self, event_id):
        """
        Filter attendees by event.
        
        Args:
            event_id: UUID of the event to filter by
            
        Returns:
            QuerySet: Attendees for the specified event
        """
        return self.filter(event_id=event_id)
    
    def for_user(self, user_id):
        """
        Filter attendees by user.
        
        Args:
            user_id: UUID of the user to filter by
            
        Returns:
            QuerySet: Attendances for the specified user
        """
        return self.filter(user_id=user_id)


class EventAttendeeManager(BaseManager.from_queryset(EventAttendeeQuerySet)):
    """
    Custom manager for EventAttendee model.
    """
    pass
