"""
Invitation and attendee models for Level 2 functionality.

Handles event invitations, attendee management, and response tracking.
"""

import uuid
from django.db import models
from django.core.exceptions import ValidationError
from .base import BaseEventModel, InviteStatus
from ..managers import InvitationManager, EventAttendeeManager


class Invitation(BaseEventModel):
    """
    Tracks invitation lifecycle and audit trail for event invitations.
    
    This model maintains the complete history of invitations sent for
    events, including who sent them, when they were sent, and when
    responses were received. It provides audit capabilities and workflow
    state management.
    
    Maintained separately from EventAttendee to keep clean audit trails
    while providing fast visibility queries through the attendee model.
    """
    
    # Override id field to use uuid.uuid4 as default
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    event = models.ForeignKey(
        "events.Event",
        on_delete=models.CASCADE,
        related_name="invitations",
        db_index=True,
        help_text="The event this invitation is for"
    )
    
    invitee = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="invitations_received",
        db_index=True,
        help_text="The user who was invited to this event"
    )
    
    status = models.CharField(
        max_length=16,
        choices=InviteStatus.choices,
        default=InviteStatus.PENDING,
        help_text="Current status of the invitation"
    )
    
    sent_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the invitation was sent"
    )
    
    responded_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When the invitee responded to the invitation"
    )
    
    objects = InvitationManager()
    
    class Meta:
        db_table = "events_invitation"
        constraints = [
            models.UniqueConstraint(
                fields=["event", "invitee"],
                name="uniq_invite_event_invitee",
                violation_error_message="User has already been invited to this event"
            )
        ]
        indexes = [
            models.Index(
                fields=["invitee", "status"],
                name="idx_invitation_invitee_status"
            ),
            models.Index(
                fields=["event", "status"],
                name="idx_invitation_event_status"
            )
        ]
        verbose_name = "Event Invitation"
        verbose_name_plural = "Event Invitations"
    
    def __str__(self):
        return f"Invitation: {self.invitee.email} -> {self.event.title} ({self.status})"
    
    def clean(self):
        """Validate invitation data."""
        super().clean()
        
        # Ensure invitee is not the event owner
        if self.event and self.invitee and self.event.owner == self.invitee:
            raise ValidationError("Cannot invite event owner to their own event")


class EventAttendee(BaseEventModel):
    """
    Junction table for event visibility and attendee response status.
    
    This model represents the effective membership of a user in an event,
    providing fast visibility queries and current response state. It's
    the primary model for determining who can see an event and their
    current response status.
    
    Maintained separately from Invitation to keep clean audit trails
    while providing fast visibility queries.
    """
    
    # Override id field to use uuid.uuid4 as default
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    event = models.ForeignKey(
        "events.Event",
        on_delete=models.CASCADE,
        related_name="attendees",
        db_index=True,
        help_text="The event this attendee is associated with"
    )
    
    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="attendances",
        db_index=True,
        help_text="The user who is attending this event"
    )
    
    status = models.CharField(
        max_length=16,
        choices=InviteStatus.choices,
        default=InviteStatus.PENDING,
        help_text="Current response status of the attendee"
    )
    
    objects = EventAttendeeManager()
    
    class Meta:
        db_table = "events_eventattendee"
        constraints = [
            models.UniqueConstraint(
                fields=["event", "user"],
                name="uniq_event_user_attendee",
                violation_error_message="User is already an attendee of this event"
            )
        ]
        indexes = [
            models.Index(
                fields=["event", "status"],
                name="idx_attendee_event_status"
            )
        ]
        verbose_name = "Event Attendee"
        verbose_name_plural = "Event Attendees"
    
    def __str__(self):
        return f"{self.user.email} - {self.event.title} ({self.status})"
    
    def clean(self):
        """Validate attendee data."""
        super().clean()
        
        # Ensure user is not the event owner (owners are automatically attendees)
        if self.event and self.user and self.event.owner == self.user:
            raise ValidationError("Event owner cannot be added as an attendee")
