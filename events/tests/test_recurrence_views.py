"""
Tests for L3 recurrence API views.

Tests all recurrence endpoints including authentication, validation,
and proper response formatting.
"""

from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status
from rest_framework.authtoken.models import Token
from django.utils import timezone
from datetime import datetime, timedelta, timezone as tz
from events.models import EventSeries, RecurrenceRule, EventException
from events.models import Event
from events.services import create_event_series

User = get_user_model()


class RecurrenceViewsTest(TestCase):
    """Test recurrence API views."""
    
    def setUp(self):
        """Set up test data."""
        self.client = APIClient()
        
        self.user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='testpass123',
            timezone='UTC'
        )
        
        self.other_user = User.objects.create_user(
            username='other@example.com',
            email='other@example.com',
            password='testpass123',
            timezone='UTC'
        )
        
        self.user_token = Token.objects.create(user=self.user)
        self.other_token = Token.objects.create(user=self.other_user)
        
        # Create a test series
        self.series = create_event_series(
            owner=self.user,
            master_event_data={
                'title': 'Daily Standup',
                'description': 'Team standup meeting',
                'start_time': '2025-01-01T09:00:00Z',
                'end_time': '2025-01-01T09:30:00Z',
                'is_all_day': False
            },
            rule_data={
                'freq': 'DAILY',
                'interval': 1,
                'count': 5
            }
        )
    
    def test_create_series_authenticated(self):
        """Test series creation with authentication."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        data = {
            'master_event': {
                'title': 'Weekly Review',
                'description': 'Weekly team review',
                'start_time': '2025-01-01T14:00:00Z',
                'end_time': '2025-01-01T15:00:00Z',
                'is_all_day': False
            },
            'rule': {
                'freq': 'WEEKLY',
                'interval': 1,
                'byweekday': 'MO,WE,FR',
                'count': 10
            }
        }
        
        response = self.client.post('/api/series/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('id', response.data)
        self.assertEqual(response.data['master_event']['title'], 'Weekly Review')
        self.assertEqual(response.data['rule']['freq'], 'WEEKLY')
    
    def test_create_series_unauthenticated(self):
        """Test series creation without authentication."""
        data = {
            'master_event': {
                'title': 'Test Event',
                'start_time': '2025-01-01T09:00:00Z',
                'end_time': '2025-01-01T10:00:00Z'
            },
            'rule': {
                'freq': 'DAILY',
                'interval': 1,
                'count': 5
            }
        }
        
        response = self.client.post('/api/series/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_create_series_invalid_data(self):
        """Test series creation with invalid data."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        data = {
            'master_event': {
                'title': 'Test Event',
                'start_time': 'invalid-datetime',
                'end_time': '2025-01-01T10:00:00Z'
            },
            'rule': {
                'freq': 'DAILY',
                'interval': 1,
                'count': 5
            }
        }
        
        response = self.client.post('/api/series/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_get_series_owner(self):
        """Test getting series as owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(f'/api/series/{self.series.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], str(self.series.id))
        self.assertEqual(response.data['master_event']['title'], 'Daily Standup')
    
    def test_get_series_non_owner(self):
        """Test getting series as non-owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.other_token.key}')
        
        response = self.client.get(f'/api/series/{self.series.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn('error', response.data)
    
    def test_get_series_unauthenticated(self):
        """Test getting series without authentication."""
        response = self.client.get(f'/api/series/{self.series.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_list_series_instances_owner(self):
        """Test listing series instances as owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(
            f'/api/series/{self.series.id}/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)  # Paginated response
        self.assertEqual(len(response.data['results']), 5)  # 5 instances
    
    def test_list_series_instances_with_timezone(self):
        """Test listing series instances with timezone."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(
            f'/api/series/{self.series.id}/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z',
                'tz': 'America/Los_Angeles'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check that local time fields are present
        first_instance = response.data['results'][0]
        self.assertIn('start_time_local', first_instance)
        self.assertIn('end_time_local', first_instance)
    
    def test_list_series_instances_missing_params(self):
        """Test listing series instances with missing parameters."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(f'/api/series/{self.series.id}/instances/')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_list_series_instances_non_owner(self):
        """Test listing series instances as non-owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.other_token.key}')
        
        response = self.client.get(
            f'/api/series/{self.series.id}/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_create_exception_cancel(self):
        """Test creating CANCEL exception."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        data = {
            'type': 'CANCEL',
            'occurrence_start': '2025-01-03T09:00:00Z'
        }
        
        response = self.client.post(
            f'/api/series/{self.series.id}/exceptions/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'ok')
        self.assertEqual(response.data['type'], 'CANCEL')
        self.assertIn('exception_id', response.data)
    
    def test_create_exception_modify(self):
        """Test creating MODIFY exception."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        data = {
            'type': 'MODIFY',
            'occurrence_start': '2025-01-03T09:00:00Z',
            'title': 'Standup (moved)',
            'start_time': '2025-01-03T10:00:00Z',
            'end_time': '2025-01-03T10:30:00Z'
        }
        
        response = self.client.post(
            f'/api/series/{self.series.id}/exceptions/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'ok')
        self.assertEqual(response.data['type'], 'MODIFY')
        self.assertIn('exception_id', response.data)
    
    def test_create_exception_invalid_occurrence(self):
        """Test creating exception with invalid occurrence."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        data = {
            'type': 'CANCEL',
            'occurrence_start': '2025-01-15T09:00:00Z'  # Not a valid occurrence
        }
        
        response = self.client.post(
            f'/api/series/{self.series.id}/exceptions/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('occurrence_start', response.data)
    
    def test_create_exception_non_owner(self):
        """Test creating exception as non-owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.other_token.key}')
        
        data = {
            'type': 'CANCEL',
            'occurrence_start': '2025-01-03T09:00:00Z'
        }
        
        response = self.client.post(
            f'/api/series/{self.series.id}/exceptions/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_split_series(self):
        """Test splitting series."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        data = {
            'occurrence_start': '2025-01-03T09:00:00Z',
            'new_master': {
                'title': 'Standup v2',
                'start_time': '2025-01-03T09:00:00Z',
                'end_time': '2025-01-03T09:30:00Z'
            }
        }
        
        response = self.client.post(
            f'/api/series/{self.series.id}/split/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('old_series_id', response.data)
        self.assertIn('new_series_id', response.data)
        
        # Verify old series has until set
        old_series = EventSeries.objects.get(id=response.data['old_series_id'])
        self.assertIsNotNone(old_series.rule.until)
        
        # Verify new series exists
        new_series = EventSeries.objects.get(id=response.data['new_series_id'])
        self.assertEqual(new_series.master_event.title, 'Standup v2')
    
    def test_split_series_non_owner(self):
        """Test splitting series as non-owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.other_token.key}')
        
        data = {
            'occurrence_start': '2025-01-03T09:00:00Z'
        }
        
        response = self.client.post(
            f'/api/series/{self.series.id}/split/',
            data,
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_delete_series(self):
        """Test deleting series."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.delete(f'/api/series/{self.series.id}/delete/')
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        
        # Verify series is deleted
        self.assertFalse(EventSeries.objects.filter(id=self.series.id).exists())
    
    def test_delete_series_non_owner(self):
        """Test deleting series as non-owner."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.other_token.key}')
        
        response = self.client.delete(f'/api/series/{self.series.id}/delete/')
        
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
    
    def test_all_instances_authenticated(self):
        """Test listing all user instances."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(
            '/api/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)  # Paginated response
        self.assertEqual(len(response.data['results']), 5)  # 5 instances
    
    def test_all_instances_with_timezone(self):
        """Test listing all instances with timezone."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(
            '/api/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z',
                'tz': 'America/New_York'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check that local time fields are present
        first_instance = response.data['results'][0]
        self.assertIn('start_time_local', first_instance)
        self.assertIn('end_time_local', first_instance)
    
    def test_all_instances_unauthenticated(self):
        """Test listing all instances without authentication."""
        response = self.client.get(
            '/api/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z'
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
    
    def test_all_instances_missing_params(self):
        """Test listing all instances with missing parameters."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get('/api/instances/')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
    
    def test_pagination_headers(self):
        """Test that pagination headers are present."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        response = self.client.get(
            f'/api/series/{self.series.id}/instances/',
            {
                'start': '2025-01-01T00:00:00Z',
                'end': '2025-01-08T00:00:00Z',
                'limit': 2
            }
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('count', response.data)
        self.assertIn('next', response.data)
        self.assertIn('previous', response.data)
        self.assertIn('results', response.data)
    
    def test_error_response_format(self):
        """Test that error responses follow the standard format."""
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {self.user_token.key}')
        
        # Test with invalid data
        data = {
            'master_event': {
                'title': '',  # Invalid empty title
                'start_time': '2025-01-01T09:00:00Z',
                'end_time': '2025-01-01T10:00:00Z'
            },
            'rule': {
                'freq': 'INVALID',  # Invalid frequency
                'interval': 1,
                'count': 5
            }
        }
        
        response = self.client.post('/api/series/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)
