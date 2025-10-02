"""
Timezone edge case tests.

Tests DST boundaries, leap days, and other timezone edge cases.
"""

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from django.test import TestCase
from django.utils import timezone as django_timezone
from test_utils.factories import make_user, make_event
from common.timezones import parse_tz, normalize_all_day


class TimezoneEdgeCaseTest(TestCase):
    """Test timezone edge cases and DST boundaries."""

    def setUp(self):
        """Set up test data."""
        self.user = make_user(
            email="dst@example.com",
            timezone="America/Los_Angeles"
        )

    def test_dst_spring_forward_all_day_event(self):
        """Test all-day event on DST spring forward day (March 10, 2024)."""
        # March 10, 2024 is DST spring forward in America/Los_Angeles
        dst_date = date(2024, 3, 10)
        
        event = make_event(
            owner=self.user,
            title="DST Spring Forward Event",
            is_all_day=True,
            event_date=dst_date
        )
        
        # Verify the event spans the correct UTC range (end-exclusive)
        # March 10, 2024 00:00 PST = March 10, 2024 08:00 UTC
        # March 11, 2024 00:00 PST = March 11, 2024 07:00 UTC (end-exclusive)
        expected_start = datetime(2024, 3, 10, 8, 0, 0, tzinfo=timezone.utc)
        expected_end = datetime(2024, 3, 11, 7, 0, 0, tzinfo=timezone.utc)
        
        self.assertEqual(event.start_time, expected_start)
        self.assertEqual(event.end_time, expected_end)

    def test_dst_fall_back_all_day_event(self):
        """Test all-day event on DST fall back day (November 3, 2024)."""
        # November 3, 2024 is DST fall back in America/Los_Angeles
        dst_date = date(2024, 11, 3)
        
        event = make_event(
            owner=self.user,
            title="DST Fall Back Event",
            is_all_day=True,
            event_date=dst_date
        )
        
        # Verify the event spans the correct UTC range (end-exclusive)
        # November 3, 2024 00:00 PDT = November 3, 2024 07:00 UTC (still PDT, not PST yet)
        # November 4, 2024 00:00 PST = November 4, 2024 08:00 UTC (end-exclusive)
        expected_start = datetime(2024, 11, 3, 7, 0, 0, tzinfo=timezone.utc)
        expected_end = datetime(2024, 11, 4, 8, 0, 0, tzinfo=timezone.utc)
        
        self.assertEqual(event.start_time, expected_start)
        self.assertEqual(event.end_time, expected_end)

    def test_leap_day_all_day_event(self):
        """Test all-day event on leap day (February 29, 2024)."""
        leap_date = date(2024, 2, 29)
        
        event = make_event(
            owner=self.user,
            title="Leap Day Event",
            is_all_day=True,
            event_date=leap_date
        )
        
        # Verify the event spans the correct UTC range (end-exclusive)
        # February 29, 2024 00:00 PST = February 29, 2024 08:00 UTC
        # March 1, 2024 00:00 PST = March 1, 2024 08:00 UTC (end-exclusive)
        expected_start = datetime(2024, 2, 29, 8, 0, 0, tzinfo=timezone.utc)
        expected_end = datetime(2024, 3, 1, 8, 0, 0, tzinfo=timezone.utc)
        
        self.assertEqual(event.start_time, expected_start)
        self.assertEqual(event.end_time, expected_end)

    def test_week_view_dst_boundary(self):
        """Test week view around DST boundary."""
        # Create events around DST spring forward
        dst_week_start = date(2024, 3, 4)  # Monday before DST change
        
        # Create events for the week
        for i in range(7):
            event_date = dst_week_start + timedelta(days=i)
            make_event(
                owner=self.user,
                title=f"Week Event {i+1}",
                is_all_day=True,
                event_date=event_date
            )
        
        # Query for the week containing DST change
        from rest_framework.test import APIClient
        from rest_framework.authtoken.models import Token
        
        token = Token.objects.create(user=self.user)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        
        response = client.get('/api/events/?view=week&date=2024-03-06')
        self.assertEqual(response.status_code, 200)
        events = response.data['results'] if 'results' in response.data else response.data
        self.assertEqual(len(events), 7)  # Should find all 7 events

    def test_month_view_month_boundary(self):
        """Test month view at month boundaries."""
        # Create events at month boundaries
        make_event(
            owner=self.user,
            title="End of Month Event",
            is_all_day=True,
            event_date=date(2024, 2, 29)  # Leap day
        )
        make_event(
            owner=self.user,
            title="Start of Month Event",
            is_all_day=True,
            event_date=date(2024, 3, 1)
        )
        
        from rest_framework.test import APIClient
        from rest_framework.authtoken.models import Token
        
        token = Token.objects.create(user=self.user)
        client = APIClient()
        client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        
        # Query for February (should include leap day)
        response = client.get('/api/events/?view=month&date=2024-02-15')
        self.assertEqual(response.status_code, 200)
        events = response.data['results'] if 'results' in response.data else response.data
        self.assertEqual(len(events), 1)
        
        # Query for March (should include start of month)
        response = client.get('/api/events/?view=month&date=2024-03-15')
        self.assertEqual(response.status_code, 200)
        events = response.data['results'] if 'results' in response.data else response.data
        self.assertEqual(len(events), 1)

    def test_timed_event_dst_boundary(self):
        """Test timed event crossing DST boundary."""
        # Create a timed event that crosses DST spring forward
        # 1:30 AM PST on March 10, 2024 (spring forward day)
        dst_time = datetime(2024, 3, 10, 1, 30, 0, tzinfo=ZoneInfo("America/Los_Angeles"))
        
        event = make_event(
            owner=self.user,
            title="DST Crossing Event",
            is_all_day=False,
            start=dst_time,
            end=dst_time + timedelta(hours=2)
        )
        
        # Verify the event is stored correctly in UTC
        # Note: The event should be converted to UTC by the serializer
        self.assertIsNotNone(event.start_time.tzinfo)
        self.assertIsNotNone(event.end_time.tzinfo)
        
        # The event should be stored as 9:30 AM UTC (1:30 AM PST)
        expected_start = datetime(2024, 3, 10, 9, 30, 0, tzinfo=timezone.utc)
        self.assertEqual(event.start_time, expected_start)
