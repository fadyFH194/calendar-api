"""
Invitation service layer tests.

Tests the service functions for invitation management with proper validation,
authorization, and business logic.
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError
from events.models import Event, Invitation, EventAttendee, InviteStatus
from events.services import send_invitations, respond_to_invitation, list_invitations_for_user, list_event_attendees
from events.exceptions import NotOwnerError
from test_utils.factories import make_user, make_event

User = get_user_model()


class SendInvitationsServiceTest(TestCase):
    """Tests for send_invitations service function."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.user1 = make_user(email="user1@example.com")
        self.user2 = make_user(email="user2@example.com")
        self.user3 = make_user(email="user3@example.com")
        self.non_owner = make_user(email="nonowner@example.com")
        self.event = make_event(owner=self.owner, title="Test Event")

    def test_owner_only_security(self):
        """Test that only event owner can send invitations."""
        with self.assertRaises(NotOwnerError):
            send_invitations(
                event=self.event,
                actor=self.non_owner,
                invitee_emails=["user1@example.com"]
            )

    def test_requires_exactly_one_input_method(self):
        """Test that exactly one of invitee_ids or invitee_emails is required."""
        # Neither provided
        with self.assertRaises(ValidationError) as cm:
            send_invitations(event=self.event, actor=self.owner)
        self.assertIn("Either invitee_ids or invitee_emails must be provided", str(cm.exception))
        
        # Both provided
        with self.assertRaises(ValidationError) as cm:
            send_invitations(
                event=self.event,
                actor=self.owner,
                invitee_ids=[str(self.user1.id)],
                invitee_emails=["user2@example.com"]
            )
        self.assertIn("Provide either invitee_ids or invitee_emails, not both", str(cm.exception))

    def test_validates_user_existence(self):
        """Test that non-existent users are rejected."""
        with self.assertRaises(ValidationError) as cm:
            send_invitations(
                event=self.event,
                actor=self.owner,
                invitee_emails=["nonexistent@example.com"]
            )
        self.assertIn("Users not found for emails", str(cm.exception))

    def test_enforces_batch_size_limit(self):
        """Test that batch size limit is enforced."""
        # Create 101 unique email addresses (without creating users)
        emails = [f"user{i}@example.com" for i in range(101)]
        
        # The service should validate batch size before checking user existence
        with self.assertRaises(ValidationError) as cm:
            send_invitations(
                event=self.event,
                actor=self.owner,
                invitee_emails=emails
            )
        # Should get batch size error, not user not found error
        self.assertIn("Maximum 100 invitees per request", str(cm.exception))

    def test_deduplicates_recipients(self):
        """Test that duplicate recipients are deduplicated."""
        result = send_invitations(
            event=self.event,
            actor=self.owner,
            invitee_emails=["user1@example.com", "user1@example.com", "user2@example.com"]
        )
        
        # Should create 2 invitations (deduplicated)
        self.assertEqual(result["created"], 2)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["skipped"]["duplicate"], 0)

    def test_excludes_owner_from_invitations(self):
        """Test that owner is excluded from invitations."""
        result = send_invitations(
            event=self.event,
            actor=self.owner,
            invitee_emails=["user1@example.com", self.owner.email, "user2@example.com"]
        )
        
        # Should create 2 invitations and skip 1 (owner)
        self.assertEqual(result["created"], 2)
        self.assertEqual(result["skipped"]["self"], 1)

    def test_reinvite_declined_invitation(self):
        """Test that re-inviting a declined invitation resets to PENDING."""
        # Create and decline an invitation
        invitation = Invitation.objects.create(
            event=self.event,
            invitee=self.user1,
            status=InviteStatus.DECLINED,
            responded_at="2025-01-01T10:00:00Z"
        )
        
        # Re-invite
        result = send_invitations(
            event=self.event,
            actor=self.owner,
            invitee_emails=["user1@example.com"]
        )
        
        # Should update the invitation
        self.assertEqual(result["created"], 0)
        self.assertEqual(result["updated"], 1)
        
        # Check invitation was reset
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, InviteStatus.PENDING)
        self.assertIsNone(invitation.responded_at)

    def test_doesnt_downgrade_accepted_attendee(self):
        """Test that already accepted attendees are not downgraded."""
        # Create accepted attendee
        EventAttendee.objects.create(
            event=self.event,
            user=self.user1,
            status=InviteStatus.ACCEPTED
        )
        
        # Send invitation
        result = send_invitations(
            event=self.event,
            actor=self.owner,
            invitee_emails=["user1@example.com"]
        )
        
        # Should skip already accepted
        self.assertEqual(result["created"], 1)  # Invitation created
        self.assertEqual(result["skipped"]["already_accepted"], 1)
        
        # Check attendee status unchanged
        attendee = EventAttendee.objects.get(event=self.event, user=self.user1)
        self.assertEqual(attendee.status, InviteStatus.ACCEPTED)

    def test_returns_accurate_summary(self):
        """Test that summary accurately reflects operations."""
        # Create some existing data
        Invitation.objects.create(
            event=self.event,
            invitee=self.user1,
            status=InviteStatus.PENDING
        )
        EventAttendee.objects.create(
            event=self.event,
            user=self.user2,
            status=InviteStatus.ACCEPTED
        )
        
        result = send_invitations(
            event=self.event,
            actor=self.owner,
            invitee_emails=["user1@example.com", "user2@example.com", "user3@example.com"]
        )
        
        # user1: duplicate invitation (PENDING), attendee created
        # user2: new invitation, already accepted attendee (skipped)
        # user3: new invitation, new attendee
        self.assertEqual(result["created"], 2)  # user2 invitation + user3 invitation
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["skipped"]["duplicate"], 1)  # user1
        self.assertEqual(result["skipped"]["already_accepted"], 1)  # user2


class RespondToInvitationServiceTest(TestCase):
    """Tests for respond_to_invitation service function."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.invitee = make_user(email="invitee@example.com")
        self.other_user = make_user(email="other@example.com")
        self.event = make_event(owner=self.owner, title="Test Event")
        self.invitation = Invitation.objects.create(
            event=self.event,
            invitee=self.invitee
        )

    def test_invitee_only_security(self):
        """Test that only invitee can respond."""
        with self.assertRaises(NotOwnerError):
            respond_to_invitation(
                invitation=self.invitation,
                actor=self.other_user,
                status=InviteStatus.ACCEPTED
            )

    def test_validates_status(self):
        """Test that only valid statuses are accepted."""
        with self.assertRaises(ValidationError) as cm:
            respond_to_invitation(
                invitation=self.invitation,
                actor=self.invitee,
                status="INVALID"
            )
        self.assertIn("Status must be one of", str(cm.exception))

    def test_idempotent_same_status(self):
        """Test that responding with same status is idempotent."""
        # First response
        result1 = respond_to_invitation(
            invitation=self.invitation,
            actor=self.invitee,
            status=InviteStatus.ACCEPTED
        )
        
        # Second response with same status
        result2 = respond_to_invitation(
            invitation=self.invitation,
            actor=self.invitee,
            status=InviteStatus.ACCEPTED
        )
        
        # Should be the same object
        self.assertEqual(result1.id, result2.id)
        self.assertEqual(result1.status, result2.status)

    def test_sets_responded_at_on_first_response(self):
        """Test that responded_at is set on first non-PENDING response."""
        self.assertIsNone(self.invitation.responded_at)
        
        respond_to_invitation(
            invitation=self.invitation,
            actor=self.invitee,
            status=InviteStatus.ACCEPTED
        )
        
        self.invitation.refresh_from_db()
        self.assertIsNotNone(self.invitation.responded_at)

    def test_syncs_attendee_status(self):
        """Test that EventAttendee status is synced with Invitation status."""
        respond_to_invitation(
            invitation=self.invitation,
            actor=self.invitee,
            status=InviteStatus.ACCEPTED
        )
        
        # Check attendee was created/updated
        attendee = EventAttendee.objects.get(event=self.event, user=self.invitee)
        self.assertEqual(attendee.status, InviteStatus.ACCEPTED)


class ListInvitationsServiceTest(TestCase):
    """Tests for list_invitations_for_user service function."""

    def setUp(self):
        """Set up test data."""
        self.user = make_user(email="user@example.com")
        self.owner = make_user(email="owner@example.com")
        self.event1 = make_event(owner=self.owner, title="Event 1")
        self.event2 = make_event(owner=self.owner, title="Event 2")
        
        # Create invitations
        self.invitation1 = Invitation.objects.create(
            event=self.event1,
            invitee=self.user,
            status=InviteStatus.PENDING
        )
        self.invitation2 = Invitation.objects.create(
            event=self.event2,
            invitee=self.user,
            status=InviteStatus.ACCEPTED
        )

    def test_returns_user_invitations(self):
        """Test that only user's invitations are returned."""
        invitations = list_invitations_for_user(user=self.user)
        
        self.assertEqual(invitations.count(), 2)
        invitation_ids = [inv.id for inv in invitations]
        self.assertIn(self.invitation1.id, invitation_ids)
        self.assertIn(self.invitation2.id, invitation_ids)

    def test_filters_by_status(self):
        """Test that status filtering works."""
        pending_invitations = list_invitations_for_user(user=self.user, status=InviteStatus.PENDING)
        accepted_invitations = list_invitations_for_user(user=self.user, status=InviteStatus.ACCEPTED)
        
        self.assertEqual(pending_invitations.count(), 1)
        self.assertEqual(accepted_invitations.count(), 1)
        self.assertEqual(pending_invitations.first().id, self.invitation1.id)
        self.assertEqual(accepted_invitations.first().id, self.invitation2.id)

    def test_orders_newest_first(self):
        """Test that invitations are ordered newest first."""
        invitations = list_invitations_for_user(user=self.user)
        invitation_list = list(invitations)
        
        # Should be ordered by -sent_at, -responded_at, -id
        self.assertEqual(invitation_list[0].id, self.invitation2.id)  # More recent
        self.assertEqual(invitation_list[1].id, self.invitation1.id)


class ListEventAttendeesServiceTest(TestCase):
    """Tests for list_event_attendees service function."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.attendee1 = make_user(email="attendee1@example.com")
        self.attendee2 = make_user(email="attendee2@example.com")
        self.non_attendee = make_user(email="nonattendee@example.com")
        self.event = make_event(owner=self.owner, title="Test Event")
        
        # Create attendees
        EventAttendee.objects.create(
            event=self.event,
            user=self.attendee1,
            status=InviteStatus.ACCEPTED
        )
        EventAttendee.objects.create(
            event=self.event,
            user=self.attendee2,
            status=InviteStatus.PENDING
        )

    def test_owner_can_view_attendees(self):
        """Test that event owner can view attendees."""
        attendees = list_event_attendees(event=self.event, actor=self.owner)
        
        self.assertEqual(attendees.count(), 2)
        attendee_emails = [att.user.email for att in attendees]
        self.assertIn(self.attendee1.email, attendee_emails)
        self.assertIn(self.attendee2.email, attendee_emails)

    def test_attendee_can_view_attendees(self):
        """Test that event attendee can view attendees."""
        attendees = list_event_attendees(event=self.event, actor=self.attendee1)
        
        self.assertEqual(attendees.count(), 2)

    def test_non_attendee_cannot_view_attendees(self):
        """Test that non-attendee cannot view attendees."""
        with self.assertRaises(NotOwnerError):
            list_event_attendees(event=self.event, actor=self.non_attendee)

    def test_orders_by_user_email(self):
        """Test that attendees are ordered by user email."""
        attendees = list_event_attendees(event=self.event, actor=self.owner)
        attendee_list = list(attendees)
        
        # Should be ordered by user__email
        self.assertEqual(attendee_list[0].user.email, self.attendee1.email)
        self.assertEqual(attendee_list[1].user.email, self.attendee2.email)
