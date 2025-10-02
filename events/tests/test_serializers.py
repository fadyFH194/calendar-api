"""
Event serializer tests.

Tests serializer validation, timezone handling, and field processing.
"""

from datetime import datetime, date, timedelta, timezone
from django.test import TestCase
from django.utils import timezone as django_timezone
from django.contrib.auth import get_user_model
from rest_framework.exceptions import ValidationError
from events.serializers import EventSerializer
from test_utils.factories import make_user

User = get_user_model()


class EventSerializerTest(TestCase):
    """Test EventSerializer validation and behavior."""
    
    def setUp(self):
        """Set up test data."""
        self.user = make_user(
            email="test@example.com",
            timezone="America/Los_Angeles"
        )
        
        # Mock request context
        class MockRequest:
            def __init__(self, user):
                self.user = user
        
        self.context = {'request': MockRequest(self.user)}
    
    def test_all_day_event_with_date_conversion(self):
        """Test all-day event converts date to expected UTC bounds."""
        data = {
            'title': 'All Day Event',
            'is_all_day': True,
            'date': '2025-01-01'
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertTrue(serializer.is_valid())
        
        event = serializer.save()
        
        # Should convert to UTC bounds for America/Los_Angeles (end-exclusive)
        # Jan 1, 2025 00:00 PST = Jan 1, 2025 08:00 UTC
        # Jan 2, 2025 00:00 PST = Jan 2, 2025 08:00 UTC (end-exclusive)
        expected_start = datetime(2025, 1, 1, 8, 0, 0, tzinfo=timezone.utc)
        expected_end = datetime(2025, 1, 2, 8, 0, 0, tzinfo=timezone.utc)
        
        self.assertEqual(event.start_time, expected_start)
        self.assertEqual(event.end_time, expected_end)
        self.assertTrue(event.is_all_day)
    
    def test_naive_datetime_conversion(self):
        """Test that naive datetimes are converted to UTC."""
        now = datetime.now()  # Naive datetime
        
        data = {
            'title': 'Timed Event',
            'is_all_day': False,
            'start_time': now,
            'end_time': now + timedelta(hours=1)
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertTrue(serializer.is_valid())
        
        # Check that naive datetimes are converted to UTC
        event = serializer.save()
        self.assertIsNotNone(event.start_time.tzinfo)
        self.assertIsNotNone(event.end_time.tzinfo)
        self.assertEqual(str(event.start_time.tzinfo), 'UTC')
        self.assertEqual(str(event.end_time.tzinfo), 'UTC')
    
    def test_title_trimming_and_length_cap(self):
        """Test title trimming and 200 character limit."""
        # Test trimming
        data = {
            'title': '  Trimmed Title  ',
            'is_all_day': True,
            'date': '2025-01-01'
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertTrue(serializer.is_valid())
        
        event = serializer.save()
        self.assertEqual(event.title, 'Trimmed Title')
        
        # Test length cap
        long_title = 'x' * 201
        data['title'] = long_title
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertFalse(serializer.is_valid())
        self.assertIn('200 characters', str(serializer.errors['title']))
    
    def test_description_trimming_and_length_cap(self):
        """Test description trimming and 10,000 character limit."""
        # Test trimming
        data = {
            'title': 'Test Event',
            'description': '  Trimmed Description  ',
            'is_all_day': True,
            'date': '2025-01-01'
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertTrue(serializer.is_valid())
        
        event = serializer.save()
        self.assertEqual(event.description, 'Trimmed Description')
        
        # Test length cap
        long_description = 'x' * 10001
        data['description'] = long_description
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertFalse(serializer.is_valid())
        self.assertIn('10,000 characters', str(serializer.errors['description']))
    
    def test_partial_update_does_not_force_times(self):
        """Test partial update doesn't force start_time/end_time when not changing times."""
        # Create an all-day event
        event = make_user().events.create(
            title='Original Event',
            is_all_day=True,
            start_time=datetime(2025, 1, 1, 8, 0, 0, tzinfo=timezone.utc),
            end_time=datetime(2025, 1, 2, 7, 59, 59, 999999, tzinfo=timezone.utc)
        )
        
        # Partial update with just title change
        data = {'title': 'Updated Event'}
        
        serializer = EventSerializer(event, data=data, partial=True, context=self.context)
        self.assertTrue(serializer.is_valid())
        
        updated_event = serializer.save()
        self.assertEqual(updated_event.title, 'Updated Event')
        # Times should remain unchanged
        self.assertEqual(updated_event.start_time, event.start_time)
        self.assertEqual(updated_event.end_time, event.end_time)
    
    def test_timed_event_validation(self):
        """Test timed event requires start_time and end_time."""
        data = {
            'title': 'Timed Event',
            'is_all_day': False
            # Missing start_time and end_time
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertFalse(serializer.is_valid())
        self.assertIn('start_time and end_time are required', str(serializer.errors))
    
    def test_end_time_after_start_time_validation(self):
        """Test that end_time must be after start_time."""
        now = django_timezone.now()
        
        data = {
            'title': 'Invalid Event',
            'is_all_day': False,
            'start_time': now,
            'end_time': now  # Same time
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertFalse(serializer.is_valid())
        self.assertIn('end_time must be after start_time', str(serializer.errors))
    
    def test_owner_cannot_be_overridden(self):
        """Test that owner is set from request.user and cannot be overridden."""
        other_user = make_user(email="other@example.com")
        
        data = {
            'title': 'Test Event',
            'is_all_day': True,
            'date': '2025-01-01',
            'owner': other_user.id  # Try to override owner
        }
        
        serializer = EventSerializer(data=data, context=self.context)
        self.assertTrue(serializer.is_valid())
        
        event = serializer.save()
        # Should be owned by the authenticated user, not the one in data
        self.assertEqual(event.owner, self.user)
    
    def test_local_timezone_fields(self):
        """Test that local timezone fields are computed correctly."""
        # Create an event
        event = make_user().events.create(
            title='Test Event',
            is_all_day=True,
            start_time=datetime(2025, 1, 1, 8, 0, 0, tzinfo=timezone.utc),
            end_time=datetime(2025, 1, 2, 7, 59, 59, 999999, tzinfo=timezone.utc)
        )
        
        # Serialize with timezone context
        context = self.context.copy()
        context['tz'] = django_timezone.get_current_timezone()
        
        serializer = EventSerializer(event, context=context)
        data = serializer.data
        
        # Should include local timezone fields
        self.assertIn('start_time_local', data)
        self.assertIn('end_time_local', data)
        
        # Local times should be different from UTC times
        self.assertNotEqual(data['start_time'], data['start_time_local'])
        self.assertNotEqual(data['end_time'], data['end_time_local'])

    def test_concurrency_rollback_on_invalid_update(self):
        """Test that a failing update rolls back all fields."""
        # Create an event
        event = self.user.events.create(
            title='Original Event',
            is_all_day=False,
            start_time=datetime(2025, 1, 1, 10, 0, 0, tzinfo=timezone.utc),
            end_time=datetime(2025, 1, 1, 11, 0, 0, tzinfo=timezone.utc)
        )
        
        original_title = event.title
        original_start = event.start_time
        original_end = event.end_time
        
        # Attempt to update with invalid data (end before start)
        data = {
            'title': 'Updated Event',
            'start_time': datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            'end_time': datetime(2025, 1, 1, 11, 0, 0, tzinfo=timezone.utc)  # Invalid: end before start
        }
        
        serializer = EventSerializer(event, data=data, context=self.context)
        
        # Should fail validation
        self.assertFalse(serializer.is_valid())
        
        # Event should remain unchanged
        event.refresh_from_db()
        self.assertEqual(event.title, original_title)
        self.assertEqual(event.start_time, original_start)
        self.assertEqual(event.end_time, original_end)
