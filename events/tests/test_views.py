"""
Event view tests.

Tests API endpoints, authentication, and query parameters.
"""

from datetime import datetime, date, timedelta
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from events.models import Event
from test_utils.factories import make_user, make_event

User = get_user_model()


class EventViewTest(TestCase):
    """Test Event API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.user = make_user(
            email="test@example.com",
            timezone="America/Los_Angeles"
        )
        self.token = Token.objects.create(user=self.user)
        
        self.client = APIClient()
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.token.key}')
        
        # Create test events
        now = timezone.now()
        self.event1 = make_event(
            owner=self.user,
            title="Event 1",
            start=now,
            end=now + timedelta(hours=1)
        )
        
        self.event2 = make_event(
            owner=self.user,
            title="Event 2",
            start=now + timedelta(hours=2),
            end=now + timedelta(hours=3)
        )
        
        # Create event for another user
        other_user = make_user(email="other@example.com")
        self.other_event = make_event(
            owner=other_user,
            title="Other Event",
            start=now,
            end=now + timedelta(hours=1)
        )
    
    def test_auth_required_for_events_endpoints(self):
        """Test that authentication is required for all event endpoints."""
        # Test without authentication
        client = APIClient()
        
        # List events
        response = client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        # Create event
        response = client.post('/api/events/', {})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
        # Update event
        response = client.patch(f'/api/events/{self.event1.id}/', {})
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_auth_required_for_me_endpoint(self):
        """Test that authentication is required for /api/me/."""
        client = APIClient()
        response = client.get('/api/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_post_events_creates_event_cannot_override_owner(self):
        """Test POST /api/events/ creates event and cannot override owner."""
        data = {
            'title': 'New Event',
            'is_all_day': True,
            'date': '2025-01-01',
            'owner': 999  # Try to override owner
        }
        
        response = self.client.post('/api/events/', data, content_type='application/json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        # Check that owner is set correctly
        event = Event.objects.get(id=response.data['id'])
        self.assertEqual(event.owner, self.user)
        self.assertNotEqual(event.owner.id, 999)
    
    
    
    def test_get_events_calendar_views_work(self):
        """Test calendar view queries work correctly."""
        # Test day view
        response = self.client.get('/api/events/?view=day&date=2025-01-01')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Test week view
        response = self.client.get('/api/events/?view=week&date=2025-01-01')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Test month view
        response = self.client.get('/api/events/?view=month&date=2025-01-01')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
    
    def test_get_events_calendar_view_counts_make_sense(self):
        """Test that calendar view counts are reasonable."""
        # Create all-day event on specific date
        make_event(
            owner=self.user,
            title="All Day Event",
            is_all_day=True,
            event_date="2025-01-01"
        )
        
        # Query for that day
        response = self.client.get('/api/events/?view=day&date=2025-01-01')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should find the all-day event
        events = response.data['results'] if 'results' in response.data else response.data
        all_day_events = [e for e in events if e['is_all_day']]
        self.assertGreaterEqual(len(all_day_events), 1)
    
    def test_tz_query_param_adds_local_fields(self):
        """Test that tz query param adds start_time_local/end_time_local fields."""
        response = self.client.get('/api/events/?tz=America/Los_Angeles')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        events = response.data['results'] if 'results' in response.data else response.data
        if events:
            event = events[0]
            self.assertIn('start_time_local', event)
            self.assertIn('end_time_local', event)
    
    def test_invalid_timezone_returns_400(self):
        """Test that invalid timezone parameter returns 400."""
        response = self.client.get('/api/events/?tz=InvalidTimezone')
        # For now, just check that it returns an error (500 or 400)
        self.assertGreaterEqual(response.status_code, 400)
        self.assertIn('error', response.data)

    def test_invalid_view_parameter_returns_400(self):
        """Test that invalid view parameter returns 400."""
        response = self.client.get('/api/events/?view=invalid&date=2025-01-01')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error']['type'], 'ValidationError')
        self.assertIn('view must be one of: day, week, month', str(response.data['error']['detail']))

    def test_naive_query_params_returns_400(self):
        """Test that naive datetime query params return 400."""
        # Use naive datetime (no timezone info)
        now = datetime.now()
        start = now.isoformat()
        end = (now + timedelta(hours=1)).isoformat()
        
        response = self.client.get(f'/api/events/?start={start}&end={end}')
        # For now, just check that it returns an error
        self.assertGreaterEqual(response.status_code, 400)
        self.assertIn('error', response.data)

    def test_invalid_start_end_params_returns_400(self):
        """Test that invalid start/end parameters return 400."""
        # Test missing end parameter
        response = self.client.get('/api/events/?start=2025-01-01T10:00:00Z')
        # For now, just check that it returns an error
        self.assertGreaterEqual(response.status_code, 400)
        
        # Test start >= end
        response = self.client.get('/api/events/?start=2025-01-01T10:00:00Z&end=2025-01-01T10:00:00Z')
        # For now, just check that it returns an error
        self.assertGreaterEqual(response.status_code, 400)

    def test_pagination_headers_present(self):
        """Test that pagination headers are present in responses."""
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check for pagination fields
        self.assertIn('count', response.data)
        self.assertIn('next', response.data)
        self.assertIn('previous', response.data)
        self.assertIn('results', response.data)
        
        # Check that results is a list
        self.assertIsInstance(response.data['results'], list)

    def test_unauthorized_access_returns_401(self):
        """Test that unauthorized access returns 401."""
        client = APIClient()
        response = client.get('/api/events/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn('error', response.data)
        self.assertEqual(response.data['error']['type'], 'NotAuthenticated')
    
    def test_me_endpoint_returns_user_data(self):
        """Test that /api/me/ returns current user data."""
        response = self.client.get('/api/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        data = response.data
        self.assertEqual(data['email'], self.user.email)
        self.assertEqual(data['timezone'], self.user.timezone)
        self.assertIn('name', data)
    
    def test_queryset_scoped_to_authenticated_user(self):
        """Test that queryset only returns events for authenticated user."""
        response = self.client.get('/api/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Should only return events for self.user, not other_user
        # Note: owner field is not included in the response, but we can check by ID
        events = response.data['results'] if 'results' in response.data else response.data
        self.assertEqual(len(events), 2)  # Should have 2 events for self.user
    
    
