"""
Event model tests.

Tests model constraints, relationships, and query methods.
"""

from datetime import datetime, timedelta
from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from events.models import Event
from test_utils.factories import make_user, make_event

User = get_user_model()


class EventModelTest(TestCase):
    """Test Event model constraints and behavior."""
    
    def setUp(self):
        """Set up test data."""
        self.user = make_user(email="test@example.com")
    
    def test_end_after_start_constraint(self):
        """Test that end_time must be after start_time."""
        now = timezone.now()
        
        # Create event with end_time <= start_time
        event = Event(
            owner=self.user,
            title="Invalid Event",
            start_time=now,
            end_time=now,  # Same time
        )
        
        with self.assertRaises(ValidationError):
            event.full_clean()
    
    def test_end_before_start_constraint(self):
        """Test that end_time before start_time raises ValidationError."""
        now = timezone.now()
        
        event = Event(
            owner=self.user,
            title="Invalid Event",
            start_time=now,
            end_time=now - timedelta(hours=1),  # End before start
        )
        
        with self.assertRaises(ValidationError):
            event.full_clean()
    
    def test_owner_cascade_delete(self):
        """Test that deleting owner removes their events."""
        # Create events for the user
        event1 = make_event(owner=self.user, title="Event 1")
        event2 = make_event(owner=self.user, title="Event 2")
        
        # Create events for another user
        other_user = make_user(email="other@example.com")
        other_event = make_event(owner=other_user, title="Other Event")
        
        # Verify events exist
        self.assertEqual(Event.objects.count(), 3)
        
        # Delete the user
        self.user.delete()
        
        # Verify only other user's events remain
        self.assertEqual(Event.objects.count(), 1)
        self.assertEqual(Event.objects.first(), other_event)
    
    def test_overlapping_returns_intersecting_events(self):
        """Test that overlapping() returns events intersecting the time range."""
        now = timezone.now()
        
        # Create events with different time ranges
        event1 = make_event(
            owner=self.user,
            title="Event 1",
            start=now,
            end=now + timedelta(hours=1)
        )
        
        event2 = make_event(
            owner=self.user,
            title="Event 2",
            start=now + timedelta(hours=2),
            end=now + timedelta(hours=3)
        )
        
        event3 = make_event(
            owner=self.user,
            title="Event 3",
            start=now + timedelta(hours=4),
            end=now + timedelta(hours=5)
        )
        
        # Query for events overlapping with 30-minute window starting at now
        query_start = now
        query_end = now + timedelta(minutes=30)
        
        overlapping = Event.objects.overlapping(query_start, query_end)
        
        # Should return event1 (overlaps) but not event2 or event3
        self.assertEqual(overlapping.count(), 1)
        self.assertEqual(overlapping.first(), event1)
    
    def test_overlapping_with_exact_boundaries(self):
        """Test overlapping query with exact boundary conditions."""
        now = timezone.now()
        
        # Create event from 1:00 to 2:00
        event = make_event(
            owner=self.user,
            title="Boundary Event",
            start=now + timedelta(hours=1),
            end=now + timedelta(hours=2)
        )
        
        # Query that touches the end boundary (2:00 to 3:00)
        query_start = now + timedelta(hours=2)
        query_end = now + timedelta(hours=3)
        
        overlapping = Event.objects.overlapping(query_start, query_end)
        
        # Should not overlap (end time is exclusive)
        self.assertEqual(overlapping.count(), 0)
        
        # Query that touches the start boundary (0:00 to 1:00)
        query_start = now
        query_end = now + timedelta(hours=1)
        
        overlapping = Event.objects.overlapping(query_start, query_end)
        
        # Should not overlap (start time is exclusive)
        self.assertEqual(overlapping.count(), 0)
    
    def test_string_representation(self):
        """Test Event string representation."""
        now = timezone.now()
        event = make_event(
            owner=self.user,
            title="Test Event",
            start=now,
            end=now + timedelta(hours=1)
        )
        
        expected = f"Test Event @ {now.isoformat()} ({self.user.email})"
        self.assertEqual(str(event), expected)
    
    def test_ordering(self):
        """Test that events are ordered by start_time, then id."""
        now = timezone.now()
        
        # Create events in reverse order
        event3 = make_event(
            owner=self.user,
            title="Event 3",
            start=now + timedelta(hours=2),
            end=now + timedelta(hours=3)
        )
        
        event1 = make_event(
            owner=self.user,
            title="Event 1",
            start=now,
            end=now + timedelta(hours=1)
        )
        
        event2 = make_event(
            owner=self.user,
            title="Event 2",
            start=now + timedelta(hours=1),
            end=now + timedelta(hours=2)
        )
        
        # Query events
        events = Event.objects.for_user(self.user.id).order_by_start()
        
        # Should be ordered by start_time
        self.assertEqual(list(events), [event1, event2, event3])
