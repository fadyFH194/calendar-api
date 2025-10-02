"""
Invitation services for invitation and attendee functionality.

Provides atomic operations for invitation management with proper validation.
"""

from datetime import datetime
from typing import Union
from uuid import UUID
from django.db import transaction
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils import timezone
from rest_framework.exceptions import ValidationError as DRFValidationError
from ..models import Event, Invitation, EventAttendee, InviteStatus
from ..exceptions import NotOwnerError
from .base import BaseEventService

User = get_user_model()


class InvitationService(BaseEventService):
    """
    Service class for invitation operations.
    """
    
    @staticmethod
    @transaction.atomic
    def send_invitations(*, event: Event, actor: User, invitee_ids: list[UUID] | None = None, invitee_emails: list[str] | None = None) -> dict:
        """
        Send invitations to users for an event.
        
        Args:
            event: The event to invite users to
            actor: The user sending the invitations (must be event owner)
            invitee_ids: List of user IDs to invite (exactly one of invitee_ids or invitee_emails required)
            invitee_emails: List of email addresses to invite (exactly one of invitee_ids or invitee_emails required)
            
        Returns:
            dict: Summary of invitation results
            
        Raises:
            NotOwnerError: If actor is not the event owner
            ValidationError: If validation fails
        """
        # Security: only event owner can send invitations
        if event.owner != actor:
            raise NotOwnerError("Only event owner can send invitations")
        
        # Validate exactly one input method
        if not invitee_ids and not invitee_emails:
            raise DRFValidationError("Either invitee_ids or invitee_emails must be provided")
        
        if invitee_ids and invitee_emails:
            raise DRFValidationError("Provide either invitee_ids or invitee_emails, not both")
        
        # Enforce batch size limit before resolving users
        if invitee_ids and len(invitee_ids) > 100:
            raise DRFValidationError("Maximum 100 invitees per request")
        elif invitee_emails and len(invitee_emails) > 100:
            raise DRFValidationError("Maximum 100 invitees per request")
        
        # Resolve users
        if invitee_ids:
            users = User.objects.filter(id__in=invitee_ids)
            found_ids = set(str(user.id) for user in users)
            missing_ids = set(str(uid) for uid in invitee_ids) - found_ids
            if missing_ids:
                raise DRFValidationError({"invitee_ids": f"Users not found for IDs: {', '.join(missing_ids)}"})
        else:
            users = User.objects.filter(email__in=[email.lower() for email in invitee_emails])
            found_emails = set(user.email.lower() for user in users)
            missing_emails = set(email.lower() for email in invitee_emails) - found_emails
            if missing_emails:
                raise DRFValidationError({"invitee_emails": f"Users not found for emails: {', '.join(missing_emails)}"})
        
        # Dedupe by user ID and exclude owner
        user_dict = {user.id: user for user in users}
        invitee_users = [user for user in user_dict.values() if user != event.owner]
        
        # Track results
        created = 0
        updated = 0
        skipped = {"self": len(users) - len(invitee_users), "duplicate": 0, "already_accepted": 0}
        
        for user in invitee_users:
            # Upsert Invitation
            invitation, invitation_created = Invitation.objects.get_or_create(
                event=event,
                invitee=user,
                defaults={'status': InviteStatus.PENDING}
            )
            
            if invitation_created:
                created += 1
            else:
                if invitation.status == InviteStatus.PENDING:
                    skipped["duplicate"] += 1
                    continue
                else:
                    # Re-invite by resetting to PENDING
                    invitation.status = InviteStatus.PENDING
                    invitation.responded_at = None
                    invitation.save(update_fields=['status', 'responded_at', 'updated_at'])
                    updated += 1
            
            # Upsert EventAttendee
            attendee, attendee_created = EventAttendee.objects.get_or_create(
                event=event,
                user=user,
                defaults={'status': InviteStatus.PENDING}
            )
            
            if not attendee_created and attendee.status == InviteStatus.ACCEPTED:
                # Don't downgrade already accepted status
                skipped["already_accepted"] += 1
            elif attendee_created or attendee.status != InviteStatus.PENDING:
                # Update to PENDING if not already accepted
                attendee.status = InviteStatus.PENDING
                attendee.save(update_fields=['status', 'updated_at'])
        
        return {
            "created": created,
            "updated": updated,
            "skipped": skipped
        }
    
    @staticmethod
    @transaction.atomic
    def respond_to_invitation(*, invitation: Invitation, actor: User, status: str) -> Invitation:
        """
        Respond to an invitation.
        
        Args:
            invitation: The invitation to respond to
            actor: The user responding (must be the invitee)
            status: The response status (ACCEPTED, DECLINED, or MAYBE)
            
        Returns:
            Invitation: The updated invitation
            
        Raises:
            NotOwnerError: If actor is not the invitee
            ValidationError: If status is invalid
        """
        # Security: only invitee can respond
        if invitation.invitee != actor:
            raise NotOwnerError("Only the invitee can respond to this invitation")
        
        # Validate status
        valid_statuses = [InviteStatus.ACCEPTED, InviteStatus.DECLINED, InviteStatus.MAYBE]
        if status not in valid_statuses:
            raise DRFValidationError(f"Status must be one of: {', '.join(valid_statuses)}")
        
        # Idempotency: if already at this status, do nothing
        if invitation.status == status:
            return invitation
        
        # Update invitation
        was_pending = invitation.status == InviteStatus.PENDING
        invitation.status = status
        
        if was_pending:
            invitation.responded_at = timezone.now()
            invitation.save(update_fields=['status', 'responded_at', 'updated_at'])
        else:
            invitation.save(update_fields=['status', 'updated_at'])
        
        # Upsert EventAttendee
        EventAttendee.objects.update_or_create(
            event=invitation.event,
            user=invitation.invitee,
            defaults={'status': status}
        )
        
        return invitation
    
    @staticmethod
    def list_invitations_for_user(*, user: User, status: str | None = None):
        """
        List invitations for a user.
        
        Args:
            user: The user to get invitations for
            status: Optional status filter
            
        Returns:
            QuerySet: Filtered invitations
        """
        queryset = Invitation.objects.for_invitee(user.id)
        
        if status:
            queryset = queryset.filter(status=status)
        
        return queryset.order_by('-sent_at', '-responded_at', '-id')
    
    @staticmethod
    def list_event_attendees(*, event: Event, actor: User):
        """
        List attendees for an event.
        
        Args:
            event: The event to get attendees for
            actor: The user requesting the list (must be owner or attendee)
            
        Returns:
            QuerySet: Event attendees
            
        Raises:
            NotOwnerError: If actor is not owner or attendee
        """
        # Security: allow if actor is owner or attendee
        is_owner = event.owner == actor
        is_attendee = EventAttendee.objects.filter(event=event, user=actor).exists()
        
        if not is_owner and not is_attendee:
            raise NotOwnerError("Only event owner or attendees can view attendee list")
        
        return EventAttendee.objects.for_event(event.id).order_by('user__email')


# Convenience functions for backward compatibility
def send_invitations(*, event: Event, actor: User, invitee_ids: list[UUID] | None = None, invitee_emails: list[str] | None = None) -> dict:
    """Send invitations to users for an event."""
    return InvitationService.send_invitations(event=event, actor=actor, invitee_ids=invitee_ids, invitee_emails=invitee_emails)


def respond_to_invitation(*, invitation: Invitation, actor: User, status: str) -> Invitation:
    """Respond to an invitation."""
    return InvitationService.respond_to_invitation(invitation=invitation, actor=actor, status=status)


def list_invitations_for_user(*, user: User, status: str | None = None):
    """List invitations for a user."""
    return InvitationService.list_invitations_for_user(user=user, status=status)


def list_event_attendees(*, event: Event, actor: User):
    """List attendees for an event."""
    return InvitationService.list_event_attendees(event=event, actor=actor)
