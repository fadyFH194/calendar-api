"""
Invitation and EventAttendee model tests.

Tests model constraints, defaults, and database indexes for invitation functionality.
"""

from django.test import TestCase
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from events.models import Event, Invitation, EventAttendee, InviteStatus
from test_utils.factories import make_user, make_event

User = get_user_model()


class InvitationModelTest(TestCase):
    """Tests for the Invitation model."""

    def setUp(self):
        """Set up test data."""
        self.user1 = make_user(email="user1@example.com")
        self.user2 = make_user(email="user2@example.com")
        self.event = make_event(owner=self.user1, title="Test Event")

    def test_invitation_defaults(self):
        """Test that invitation defaults to PENDING status."""
        invitation = Invitation.objects.create(
            event=self.event,
            invitee=self.user2
        )
        
        self.assertEqual(invitation.status, InviteStatus.PENDING)
        self.assertIsNotNone(invitation.sent_at)
        self.assertIsNone(invitation.responded_at)

    def test_invitation_unique_constraint(self):
        """Test that unique constraint prevents duplicate (event, invitee) pairs."""
        # Create first invitation
        Invitation.objects.create(
            event=self.event,
            invitee=self.user2
        )
        
        # Attempt to create duplicate invitation
        with self.assertRaises(IntegrityError):
            Invitation.objects.create(
                event=self.event,
                invitee=self.user2
            )

    def test_invitation_string_representation(self):
        """Test invitation string representation."""
        invitation = Invitation.objects.create(
            event=self.event,
            invitee=self.user2,
            status=InviteStatus.ACCEPTED
        )
        
        expected = f"Invitation: {self.user2.email} -> {self.event.title} (ACCEPTED)"
        self.assertEqual(str(invitation), expected)

    def test_invitation_clean_prevents_self_invite(self):
        """Test that clean() prevents inviting event owner."""
        invitation = Invitation(
            event=self.event,
            invitee=self.event.owner  # Same as owner
        )
        
        with self.assertRaises(Exception):  # ValidationError from clean()
            invitation.clean()


class EventAttendeeModelTest(TestCase):
    """Tests for the EventAttendee model."""

    def setUp(self):
        """Set up test data."""
        self.user1 = make_user(email="user1@example.com")
        self.user2 = make_user(email="user2@example.com")
        self.event = make_event(owner=self.user1, title="Test Event")

    def test_attendee_defaults(self):
        """Test that attendee defaults to PENDING status."""
        attendee = EventAttendee.objects.create(
            event=self.event,
            user=self.user2
        )
        
        self.assertEqual(attendee.status, InviteStatus.PENDING)

    def test_attendee_unique_constraint(self):
        """Test that unique constraint prevents duplicate (event, user) pairs."""
        # Create first attendee
        EventAttendee.objects.create(
            event=self.event,
            user=self.user2
        )
        
        # Attempt to create duplicate attendee
        with self.assertRaises(IntegrityError):
            EventAttendee.objects.create(
                event=self.event,
                user=self.user2
            )

    def test_attendee_string_representation(self):
        """Test attendee string representation."""
        attendee = EventAttendee.objects.create(
            event=self.event,
            user=self.user2,
            status=InviteStatus.ACCEPTED
        )
        
        expected = f"{self.user2.email} - {self.event.title} (ACCEPTED)"
        self.assertEqual(str(attendee), expected)

    def test_attendee_clean_prevents_owner_attendee(self):
        """Test that clean() prevents adding event owner as attendee."""
        attendee = EventAttendee(
            event=self.event,
            user=self.event.owner  # Same as owner
        )
        
        with self.assertRaises(Exception):  # ValidationError from clean()
            attendee.clean()


class DatabaseIndexTest(TestCase):
    """Tests for database indexes."""

    def test_invitation_indexes_exist(self):
        """Test that invitation indexes exist in database."""
        from django.db import connection
        
        # Skip this test for SQLite as it doesn't have pg_indexes
        if connection.vendor == 'sqlite':
            self.skipTest("Index testing not supported on SQLite")
        
        with connection.cursor() as cursor:
            # Check for invitation indexes
            cursor.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'events_invitation' 
                AND indexname IN (
                    'idx_invitation_invitee_status',
                    'idx_invitation_event_status'
                )
            """)
            indexes = [row[0] for row in cursor.fetchall()]
            
            self.assertIn('idx_invitation_invitee_status', indexes)
            self.assertIn('idx_invitation_event_status', indexes)

    def test_attendee_indexes_exist(self):
        """Test that attendee indexes exist in database."""
        from django.db import connection
        
        # Skip this test for SQLite as it doesn't have pg_indexes
        if connection.vendor == 'sqlite':
            self.skipTest("Index testing not supported on SQLite")
        
        with connection.cursor() as cursor:
            # Check for attendee indexes
            cursor.execute("""
                SELECT indexname FROM pg_indexes 
                WHERE tablename = 'events_eventattendee' 
                AND indexname = 'idx_attendee_event_status'
            """)
            indexes = [row[0] for row in cursor.fetchall()]
            
            self.assertIn('idx_attendee_event_status', indexes)

    def test_unique_constraints_exist(self):
        """Test that unique constraints exist in database."""
        from django.db import connection
        
        # Skip this test for SQLite as it doesn't have pg_constraint
        if connection.vendor == 'sqlite':
            self.skipTest("Constraint testing not supported on SQLite")
        
        with connection.cursor() as cursor:
            # Check for unique constraints
            cursor.execute("""
                SELECT conname FROM pg_constraint 
                WHERE conname IN (
                    'uniq_invite_event_invitee',
                    'uniq_event_user_attendee'
                )
            """)
            constraints = [row[0] for row in cursor.fetchall()]
            
            self.assertIn('uniq_invite_event_invitee', constraints)
            self.assertIn('uniq_event_user_attendee', constraints)
