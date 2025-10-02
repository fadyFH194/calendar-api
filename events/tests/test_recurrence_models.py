"""
Tests for L3 recurrence models.

Tests model creation, constraints, and basic functionality.
"""

from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.contrib.auth import get_user_model
from events.models import (
    RecurrenceRule, EventSeries, EventException, 
    RecurrenceFrequency, EventExceptionType
)
from events.models import Event

User = get_user_model()


class RecurrenceRuleModelTest(TestCase):
    """Test RecurrenceRule model functionality."""
    
    def test_create_recurrence_rule(self):
        """Test basic rule creation."""
        rule = RecurrenceRule.objects.create(
            freq=RecurrenceFrequency.DAILY,
            interval=1,
            count=10
        )
        
        self.assertEqual(rule.freq, RecurrenceFrequency.DAILY)
        self.assertEqual(rule.interval, 1)
        self.assertEqual(rule.count, 10)
        self.assertIsNone(rule.until)
        self.assertEqual(rule.wkst, 0)  # Default Monday
    
    def test_rule_with_until(self):
        """Test rule with until date."""
        from django.utils import timezone
        
        until_date = timezone.now() + timezone.timedelta(days=30)
        rule = RecurrenceRule.objects.create(
            freq=RecurrenceFrequency.WEEKLY,
            interval=2,
            until=until_date
        )
        
        self.assertEqual(rule.freq, RecurrenceFrequency.WEEKLY)
        self.assertEqual(rule.interval, 2)
        self.assertEqual(rule.until, until_date)
        self.assertIsNone(rule.count)
    
    def test_rule_with_byweekday(self):
        """Test rule with specific weekdays."""
        rule = RecurrenceRule.objects.create(
            freq=RecurrenceFrequency.WEEKLY,
            interval=1,
            byweekday="MO,WE,FR",
            count=5
        )
        
        self.assertEqual(rule.byweekday, "MO,WE,FR")
    
    def test_rule_validation_interval(self):
        """Test interval validation."""
        with self.assertRaises(ValidationError):
            rule = RecurrenceRule(freq=RecurrenceFrequency.DAILY, interval=0)
            rule.full_clean()
    
    def test_rule_validation_wkst(self):
        """Test week start validation."""
        with self.assertRaises(ValidationError):
            rule = RecurrenceRule(freq=RecurrenceFrequency.DAILY, wkst=7)
            rule.full_clean()
    
    def test_rule_validation_byweekday(self):
        """Test weekday validation."""
        with self.assertRaises(ValidationError):
            rule = RecurrenceRule(freq=RecurrenceFrequency.WEEKLY, byweekday="INVALID")
            rule.full_clean()
    
    def test_rule_validation_count_until_mutual_exclusivity(self):
        """Test count and until mutual exclusivity."""
        with self.assertRaises(ValidationError):
            rule = RecurrenceRule(
                freq=RecurrenceFrequency.DAILY,
                count=5,
                until="2025-12-31T23:59:59Z"
            )
            rule.full_clean()


class EventSeriesModelTest(TestCase):
    """Test EventSeries model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='testpass123',
            timezone='UTC'
        )
        
        self.master_event = Event.objects.create(
            title='Test Event',
            description='Test Description',
            start_time='2025-01-01T10:00:00Z',
            end_time='2025-01-01T11:00:00Z',
            is_all_day=False,
            owner=self.user
        )
        
        self.rule = RecurrenceRule.objects.create(
            freq=RecurrenceFrequency.DAILY,
            interval=1,
            count=10
        )
    
    def test_create_event_series(self):
        """Test basic series creation."""
        series = EventSeries.objects.create(
            owner=self.user,
            master_event=self.master_event,
            rule=self.rule
        )
        
        self.assertEqual(series.owner, self.user)
        self.assertEqual(series.master_event, self.master_event)
        self.assertEqual(series.rule, self.rule)
    
    def test_series_unique_master_event(self):
        """Test unique constraint on master_event."""
        # Create first series
        EventSeries.objects.create(
            owner=self.user,
            master_event=self.master_event,
            rule=self.rule
        )
        
        # Try to create second series with same master event
        with self.assertRaises(IntegrityError):
            EventSeries.objects.create(
                owner=self.user,
                master_event=self.master_event,
                rule=self.rule
            )
    
    def test_series_string_representation(self):
        """Test string representation."""
        series = EventSeries.objects.create(
            owner=self.user,
            master_event=self.master_event,
            rule=self.rule
        )
        
        expected = f"Series: {self.master_event.title} ({self.rule.freq})"
        self.assertEqual(str(series), expected)


class EventExceptionModelTest(TestCase):
    """Test EventException model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='test@example.com',
            email='test@example.com',
            password='testpass123',
            timezone='UTC'
        )
        
        self.master_event = Event.objects.create(
            title='Test Event',
            description='Test Description',
            start_time='2025-01-01T10:00:00Z',
            end_time='2025-01-01T11:00:00Z',
            is_all_day=False,
            owner=self.user
        )
        
        self.rule = RecurrenceRule.objects.create(
            freq=RecurrenceFrequency.DAILY,
            interval=1,
            count=10
        )
        
        self.series = EventSeries.objects.create(
            owner=self.user,
            master_event=self.master_event,
            rule=self.rule
        )
    
    def test_create_cancel_exception(self):
        """Test CANCEL exception creation."""
        from django.utils import timezone
        
        occurrence_start = timezone.now()
        exception = EventException.objects.create(
            series=self.series,
            occurrence_start=occurrence_start,
            type=EventExceptionType.CANCEL
        )
        
        self.assertEqual(exception.series, self.series)
        self.assertEqual(exception.occurrence_start, occurrence_start)
        self.assertEqual(exception.type, EventExceptionType.CANCEL)
        self.assertIsNone(exception.modified_event)
    
    def test_create_modify_exception(self):
        """Test MODIFY exception creation."""
        from django.utils import timezone
        
        occurrence_start = timezone.now()
        modified_event = Event.objects.create(
            title='Modified Event',
            description='Modified Description',
            start_time='2025-01-01T12:00:00Z',
            end_time='2025-01-01T13:00:00Z',
            is_all_day=False,
            owner=self.user
        )
        
        exception = EventException.objects.create(
            series=self.series,
            occurrence_start=occurrence_start,
            type=EventExceptionType.MODIFY,
            modified_event=modified_event
        )
        
        self.assertEqual(exception.series, self.series)
        self.assertEqual(exception.occurrence_start, occurrence_start)
        self.assertEqual(exception.type, EventExceptionType.MODIFY)
        self.assertEqual(exception.modified_event, modified_event)
    
    def test_exception_unique_constraint(self):
        """Test unique constraint on (series, occurrence_start)."""
        from django.utils import timezone
        
        occurrence_start = timezone.now()
        
        # Create first exception
        EventException.objects.create(
            series=self.series,
            occurrence_start=occurrence_start,
            type=EventExceptionType.CANCEL
        )
        
        # Try to create second exception with same series and occurrence_start
        with self.assertRaises(IntegrityError):
            EventException.objects.create(
                series=self.series,
                occurrence_start=occurrence_start,
                type=EventExceptionType.MODIFY
            )
    
    def test_exception_validation_modify_requires_event(self):
        """Test MODIFY exception requires modified_event."""
        from django.utils import timezone
        
        occurrence_start = timezone.now()
        
        with self.assertRaises(ValidationError):
            exception = EventException(
                series=self.series,
                occurrence_start=occurrence_start,
                type=EventExceptionType.MODIFY
            )
            exception.full_clean()
    
    def test_exception_validation_cancel_no_event(self):
        """Test CANCEL exception should not have modified_event."""
        from django.utils import timezone
        
        occurrence_start = timezone.now()
        modified_event = Event.objects.create(
            title='Modified Event',
            start_time='2025-01-01T12:00:00Z',
            end_time='2025-01-01T13:00:00Z',
            owner=self.user
        )
        
        with self.assertRaises(ValidationError):
            exception = EventException(
                series=self.series,
                occurrence_start=occurrence_start,
                type=EventExceptionType.CANCEL,
                modified_event=modified_event
            )
            exception.full_clean()
    
    def test_exception_string_representation(self):
        """Test string representation."""
        from django.utils import timezone
        
        occurrence_start = timezone.now()
        exception = EventException.objects.create(
            series=self.series,
            occurrence_start=occurrence_start,
            type=EventExceptionType.CANCEL
        )
        
        expected = f"Exception: {EventExceptionType.CANCEL} at {occurrence_start}"
        self.assertEqual(str(exception), expected)
