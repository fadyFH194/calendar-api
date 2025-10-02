"""
Invitation API view tests.

Tests the invitation and attendee API endpoints with proper authentication,
authorization, and error handling.
"""

from datetime import datetime, timezone
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from events.models import Event, Invitation, EventAttendee, InviteStatus
from test_utils.factories import make_user, make_event

User = get_user_model()


class EventInviteViewTest(TestCase):
    """Tests for POST /api/events/{event_id}/invite/ endpoint."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.user1 = make_user(email="user1@example.com")
        self.user2 = make_user(email="user2@example.com")
        self.non_owner = make_user(email="nonowner@example.com")
        
        self.owner_token = Token.objects.create(user=self.owner)
        self.non_owner_token = Token.objects.create(user=self.non_owner)
        
        self.event = make_event(owner=self.owner, title="Test Event")
        
        self.client = APIClient()

    def test_owner_can_send_invitations_by_email(self):
        """Test that event owner can send invitations by email."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        data = {"invitee_emails": ["user1@example.com", "user2@example.com"]}
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["created"], 2)
        self.assertEqual(response.data["updated"], 0)
        self.assertEqual(response.data["skipped"]["self"], 0)

    def test_owner_can_send_invitations_by_id(self):
        """Test that event owner can send invitations by ID."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        data = {"invitee_ids": [str(self.user1.id), str(self.user2.id)]}
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["created"], 2)

    def test_non_owner_cannot_send_invitations(self):
        """Test that non-owner cannot send invitations."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.non_owner_token.key}')
        
        data = {"invitee_emails": ["user1@example.com"]}
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_validates_request_body_modes(self):
        """Test that request body validation works."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        # Both modes provided
        data = {
            "invitee_emails": ["user1@example.com"],
            "invitee_ids": [str(self.user1.id)]
        }
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Provide either invitee_emails or invitee_ids, not both", str(response.data))

    def test_blocks_self_invite(self):
        """Test that self-invite is blocked."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        data = {"invitee_emails": [self.owner.email]}
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["skipped"]["self"], 1)

    def test_ignores_duplicates(self):
        """Test that duplicate invitations are ignored."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        # Create existing invitation
        Invitation.objects.create(
            event=self.event,
            invitee=self.user1,
            status=InviteStatus.PENDING
        )
        
        data = {"invitee_emails": ["user1@example.com"]}
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["skipped"]["duplicate"], 1)

    def test_returns_consistent_error_shape(self):
        """Test that error responses have consistent shape."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        # Invalid data
        data = {"invalid_field": "value"}
        response = self.client.post(
            reverse('event-invite', args=[self.event.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)


class InvitationsListViewTest(TestCase):
    """Tests for GET /api/invitations/ endpoint."""

    def setUp(self):
        """Set up test data."""
        self.user = make_user(email="user@example.com")
        self.owner = make_user(email="owner@example.com")
        self.other_user = make_user(email="other@example.com")
        
        self.user_token = Token.objects.create(user=self.user)
        self.other_token = Token.objects.create(user=self.other_user)
        
        self.event1 = make_event(owner=self.owner, title="Event 1")
        self.event2 = make_event(owner=self.owner, title="Event 2")
        
        # Create invitations for user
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
        
        # Create invitation for other user
        Invitation.objects.create(
            event=self.event1,
            invitee=self.other_user,
            status=InviteStatus.PENDING
        )
        
        self.client = APIClient()

    def test_returns_only_current_user_invitations(self):
        """Test that only current user's invitations are returned."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(reverse('invitations-list'))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        invitation_ids = [inv["id"] for inv in response.data]
        self.assertIn(str(self.invitation1.id), invitation_ids)
        self.assertIn(str(self.invitation2.id), invitation_ids)

    def test_filters_by_status(self):
        """Test that status filtering works."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(reverse('invitations-list') + '?status=PENDING')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["status"], "PENDING")

    def test_orders_newest_first(self):
        """Test that invitations are ordered newest first."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(reverse('invitations-list'))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Should be ordered by -sent_at, -responded_at, -id
        self.assertEqual(response.data[0]["id"], str(self.invitation2.id))
        self.assertEqual(response.data[1]["id"], str(self.invitation1.id))

    def test_includes_event_summary(self):
        """Test that event summary is included in response."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(reverse('invitations-list'))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        invitation = response.data[0]
        self.assertIn("event", invitation)
        self.assertIn("id", invitation["event"])
        self.assertIn("title", invitation["event"])
        self.assertIn("owner", invitation["event"])


class InvitationRespondViewTest(TestCase):
    """Tests for POST /api/invitations/{invitation_id}/respond/ endpoint."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.invitee = make_user(email="invitee@example.com")
        self.other_user = make_user(email="other@example.com")
        
        self.invitee_token = Token.objects.create(user=self.invitee)
        self.other_token = Token.objects.create(user=self.other_user)
        
        self.event = make_event(owner=self.owner, title="Test Event")
        self.invitation = Invitation.objects.create(
            event=self.event,
            invitee=self.invitee
        )
        
        self.client = APIClient()

    def test_invitee_can_respond(self):
        """Test that invitee can respond to invitation."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.invitee_token.key}')
        
        data = {"status": "ACCEPTED"}
        response = self.client.post(
            reverse('invitation-respond', args=[self.invitation.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["status"], "ACCEPTED")
        self.assertIsNotNone(response.data["responded_at"])

    def test_other_user_cannot_respond(self):
        """Test that other user cannot respond to invitation."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.other_token.key}')
        
        data = {"status": "ACCEPTED"}
        response = self.client.post(
            reverse('invitation-respond', args=[self.invitation.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_updates_both_invitation_and_attendee(self):
        """Test that both Invitation and EventAttendee are updated."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.invitee_token.key}')
        
        data = {"status": "ACCEPTED"}
        response = self.client.post(
            reverse('invitation-respond', args=[self.invitation.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check invitation updated
        self.invitation.refresh_from_db()
        self.assertEqual(self.invitation.status, InviteStatus.ACCEPTED)
        
        # Check attendee created/updated
        attendee = EventAttendee.objects.get(event=self.event, user=self.invitee)
        self.assertEqual(attendee.status, InviteStatus.ACCEPTED)

    def test_idempotent_response(self):
        """Test that responding with same status is idempotent."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.invitee_token.key}')
        
        # First response
        data = {"status": "ACCEPTED"}
        response1 = self.client.post(
            reverse('invitation-respond', args=[self.invitation.id]),
            data,
            format='json'
        )
        
        # Second response with same status
        response2 = self.client.post(
            reverse('invitation-respond', args=[self.invitation.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response1.status_code, status.HTTP_200_OK)
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertEqual(response1.data["id"], response2.data["id"])

    def test_returns_consistent_error_shape(self):
        """Test that error responses have consistent shape."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.invitee_token.key}')
        
        # Invalid status
        data = {"status": "INVALID"}
        response = self.client.post(
            reverse('invitation-respond', args=[self.invitation.id]),
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)


class EventAttendeesViewTest(TestCase):
    """Tests for GET /api/events/{event_id}/attendees/ endpoint."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.attendee1 = make_user(email="attendee1@example.com")
        self.attendee2 = make_user(email="attendee2@example.com")
        self.non_attendee = make_user(email="nonattendee@example.com")
        
        self.owner_token = Token.objects.create(user=self.owner)
        self.attendee1_token = Token.objects.create(user=self.attendee1)
        self.non_attendee_token = Token.objects.create(user=self.non_attendee)
        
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
        
        self.client = APIClient()

    def test_owner_can_view_attendees(self):
        """Test that event owner can view attendees."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        response = self.client.get(reverse('event-attendees', args=[self.event.id]))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        attendee_emails = [att["user"]["email"] for att in response.data]
        self.assertIn(self.attendee1.email, attendee_emails)
        self.assertIn(self.attendee2.email, attendee_emails)

    def test_attendee_can_view_attendees(self):
        """Test that event attendee can view attendees."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.attendee1_token.key}')
        
        response = self.client.get(reverse('event-attendees', args=[self.event.id]))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_non_attendee_cannot_view_attendees(self):
        """Test that non-attendee cannot view attendees."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.non_attendee_token.key}')
        
        response = self.client.get(reverse('event-attendees', args=[self.event.id]))
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("error", response.data)

    def test_includes_user_details(self):
        """Test that user details are included in response."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        response = self.client.get(reverse('event-attendees', args=[self.event.id]))
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        attendee = response.data[0]
        self.assertIn("user", attendee)
        self.assertIn("id", attendee["user"])
        self.assertIn("email", attendee["user"])
        self.assertIn("timezone", attendee["user"])


class MyEventsViewTest(TestCase):
    """Tests for GET /api/events/my/ endpoint."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.invitee = make_user(email="invitee@example.com")
        self.other_user = make_user(email="other@example.com")
        
        self.owner_token = Token.objects.create(user=self.owner)
        self.invitee_token = Token.objects.create(user=self.invitee)
        self.other_token = Token.objects.create(user=self.other_user)
        
        # Create owned event
        self.owned_event = make_event(
            owner=self.owner,
            title="Owned Event",
            start=datetime(2025, 1, 15, 10, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 15, 11, 0, tzinfo=timezone.utc)
        )
        
        # Create invited event
        self.invited_event = make_event(
            owner=self.other_user,
            title="Invited Event",
            start=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 15, 15, 0, tzinfo=timezone.utc)
        )
        
        # Create invitation and attendee
        Invitation.objects.create(
            event=self.invited_event,
            invitee=self.owner,
            status=InviteStatus.ACCEPTED
        )
        EventAttendee.objects.create(
            event=self.invited_event,
            user=self.owner,
            status=InviteStatus.ACCEPTED
        )
        
        self.client = APIClient()

    def test_returns_owned_and_invited_events(self):
        """Test that both owned and invited events are returned."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        response = self.client.get('/api/events/my/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        
        event_titles = [event["title"] for event in response.data["results"]]
        self.assertIn("Owned Event", event_titles)
        self.assertIn("Invited Event", event_titles)

    def test_supports_same_filters_as_l1(self):
        """Test that same filters as L1 list are supported."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        # Test time range filter
        start_time = "2025-01-15T09:00:00Z"
        end_time = "2025-01-15T16:00:00Z"
        response = self.client.get(f'/api/events/my/?start={start_time}&end={end_time}')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        
        # Test calendar view filter
        response = self.client.get('/api/events/my/?view=day&date=2025-01-15&tz=America/Los_Angeles')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)

    def test_includes_local_timezone_fields(self):
        """Test that local timezone fields are included when tz param provided."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        response = self.client.get('/api/events/my/?tz=America/Los_Angeles')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        event = response.data["results"][0]
        self.assertIn("start_time_local", event)
        self.assertIn("end_time_local", event)

    def test_pagination_works(self):
        """Test that pagination works correctly."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        response = self.client.get('/api/events/my/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("count", response.data)
        self.assertIn("next", response.data)
        self.assertIn("previous", response.data)
        self.assertIn("results", response.data)


class BackwardCompatibilityTest(TestCase):
    """Tests to ensure L1 endpoints remain unchanged."""

    def setUp(self):
        """Set up test data."""
        self.owner = make_user(email="owner@example.com")
        self.invitee = make_user(email="invitee@example.com")
        
        self.owner_token = Token.objects.create(user=self.owner)
        self.invitee_token = Token.objects.create(user=self.invitee)
        
        # Create owned event
        self.owned_event = make_event(
            owner=self.owner,
            title="Owned Event",
            start=datetime(2025, 1, 15, 10, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 15, 11, 0, tzinfo=timezone.utc)
        )
        
        # Create invited event
        self.invited_event = make_event(
            owner=self.invitee,
            title="Invited Event",
            start=datetime(2025, 1, 15, 14, 0, tzinfo=timezone.utc),
            end=datetime(2025, 1, 15, 15, 0, tzinfo=timezone.utc)
        )
        
        # Create invitation and attendee
        Invitation.objects.create(
            event=self.invited_event,
            invitee=self.owner,
            status=InviteStatus.ACCEPTED
        )
        EventAttendee.objects.create(
            event=self.invited_event,
            user=self.owner,
            status=InviteStatus.ACCEPTED
        )
        
        self.client = APIClient()

    def test_l1_events_list_remains_owned_only(self):
        """Test that L1 /api/events/ remains owned-only."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.owner_token.key}')
        
        response = self.client.get('/api/events/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)  # Only owned event
        self.assertEqual(response.data["results"][0]["title"], "Owned Event")

    def test_invitee_l1_events_list_empty(self):
        """Test that invitee's L1 list shows only owned events."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.invitee_token.key}')
        
        response = self.client.get('/api/events/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)  # Only owned event
        self.assertEqual(response.data["results"][0]["title"], "Invited Event")
