"""
Recurrence serializers for recurring event functionality.

Provides serializers for recurrence rules, event series, and exceptions.
"""

from rest_framework import serializers
from ..models import RecurrenceRule, EventSeries, EventException
from .events import EventSerializer


class RecurrenceRuleSerializer(serializers.ModelSerializer):
    """
    Serializer for reading recurrence rule data.
    """
    
    class Meta:
        model = RecurrenceRule
        fields = ['id', 'freq', 'interval', 'byweekday', 'count', 'until', 'wkst']
        read_only_fields = ['id']


class RecurrenceRuleCreateSerializer(serializers.ModelSerializer):
    """
    Serializer for creating recurrence rules with validation.
    """
    
    class Meta:
        model = RecurrenceRule
        fields = ['freq', 'interval', 'byweekday', 'count', 'until', 'wkst']
    
    def validate_interval(self, value):
        """Validate interval is at least 1."""
        if value < 1:
            raise serializers.ValidationError("Interval must be at least 1")
        return value
    
    def validate_wkst(self, value):
        """Validate week start is 0-6."""
        if value < 0 or value > 6:
            raise serializers.ValidationError("Week start must be between 0 (Monday) and 6 (Sunday)")
        return value
    
    def validate_byweekday(self, value):
        """Validate and normalize weekday tokens."""
        if not value:
            return value
        
        valid_days = {"MO", "TU", "WE", "TH", "FR", "SA", "SU"}
        days = [day.strip().upper() for day in value.split(",")]
        
        invalid_days = [day for day in days if day not in valid_days]
        if invalid_days:
            raise serializers.ValidationError(f"Invalid weekdays: {', '.join(invalid_days)}")
        
        return ",".join(days)
    
    def validate(self, data):
        """Validate mutual exclusivity of count and until."""
        count = data.get('count')
        until = data.get('until')
        
        if count is not None and until is not None:
            raise serializers.ValidationError("Cannot specify both count and until")
        
        return data


class EventSeriesSerializer(serializers.ModelSerializer):
    """
    Serializer for reading event series data.
    """
    owner = serializers.SerializerMethodField()
    master_event = serializers.SerializerMethodField()
    rule = RecurrenceRuleSerializer(read_only=True)
    
    class Meta:
        model = EventSeries
        fields = ['id', 'owner', 'master_event', 'rule', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_owner(self, obj):
        """Return owner information."""
        return {
            'id': str(obj.owner.id),
            'email': obj.owner.email
        }
    
    def get_master_event(self, obj):
        """Return minimal master event information."""
        event = obj.master_event
        return {
            'id': str(event.id),
            'title': event.title,
            'description': event.description,
            'start_time': event.start_time,
            'end_time': event.end_time,
            'is_all_day': event.is_all_day
        }


class EventSeriesCreateSerializer(serializers.Serializer):
    """
    Serializer for creating event series with master event and rule.
    """
    master_event = serializers.DictField()
    rule = RecurrenceRuleCreateSerializer()
    
    def validate_master_event(self, value):
        """Validate master event data using existing EventSerializer logic."""
        # Reuse existing validation logic
        event_serializer = EventSerializer(data=value)
        if not event_serializer.is_valid():
            raise serializers.ValidationError(event_serializer.errors)
        return value
    
    def validate(self, data):
        """Validate overall series data."""
        # Ensure owner is set from request context
        request = self.context.get('request')
        if not request or not request.user:
            raise serializers.ValidationError("User context required")
        
        data['owner'] = request.user
        return data


class EventInstanceSerializer(serializers.Serializer):
    """
    Read-only serializer for computed event instances.
    """
    series_id = serializers.UUIDField()
    instance_id = serializers.UUIDField()
    start_time = serializers.DateTimeField()
    end_time = serializers.DateTimeField()
    is_all_day = serializers.BooleanField()
    title = serializers.CharField()
    description = serializers.CharField()
    source = serializers.CharField()  # "MASTER" or "EXCEPTION"
    event_id = serializers.UUIDField(required=False, allow_null=True)
    start_time_local = serializers.DateTimeField(required=False, allow_null=True)
    end_time_local = serializers.DateTimeField(required=False, allow_null=True)


class EventExceptionCreateSerializer(serializers.Serializer):
    """
    Serializer for creating event exceptions.
    """
    type = serializers.ChoiceField(choices=['CANCEL', 'MODIFY'])
    occurrence_start = serializers.DateTimeField()
    
    # Fields for MODIFY type
    title = serializers.CharField(required=False, allow_blank=True)
    description = serializers.CharField(required=False, allow_blank=True)
    is_all_day = serializers.BooleanField(required=False)
    date = serializers.DateField(required=False)  # For all-day events
    start_time = serializers.DateTimeField(required=False)
    end_time = serializers.DateTimeField(required=False)
    
    def validate_occurrence_start(self, value):
        """Validate occurrence start is timezone-aware."""
        if not value.tzinfo:
            raise serializers.ValidationError("Occurrence start must be timezone-aware")
        return value
    
    def validate(self, data):
        """Validate exception data based on type."""
        exception_type = data.get('type')
        
        if exception_type == 'MODIFY':
            # For MODIFY, validate we have either all-day or timed fields
            is_all_day = data.get('is_all_day', False)
            has_date = 'date' in data and data['date'] is not None
            has_times = ('start_time' in data and data['start_time'] is not None and 
                        'end_time' in data and data['end_time'] is not None)
            
            if is_all_day and not has_date:
                raise serializers.ValidationError("All-day events require a date")
            
            if not is_all_day and not has_times:
                raise serializers.ValidationError("Timed events require start_time and end_time")
            
            if is_all_day and has_times:
                raise serializers.ValidationError("Cannot specify both all-day date and timed fields")
        
        return data
