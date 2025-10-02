"""
Event serializers for core event functionality.

Provides serializers for Event model with timezone handling and validation.
"""

from datetime import datetime, date
from zoneinfo import ZoneInfo
from rest_framework import serializers
from .base import BaseEventSerializer
from common.timezones import parse_tz, to_utc, to_tz, normalize_all_day


class EventSerializer(BaseEventSerializer):
    """
    Strict serializer for Event model with timezone handling and validation.
    
    Handles both timed events and all-day events with proper timezone conversion.
    All datetimes are stored in UTC and converted to user timezone for display.
    """
    
    # Read-only computed fields for local timezone display
    start_time_local = serializers.SerializerMethodField(read_only=True)
    end_time_local = serializers.SerializerMethodField(read_only=True)
    
    # Optional date field for all-day events
    date = serializers.DateField(write_only=True, required=False)
    
    class Meta:
        from ..models import Event
        model = Event
        fields = (
            'id', 'title', 'description', 'is_all_day', 'date',
            'start_time', 'end_time', 'start_time_local', 'end_time_local',
            'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'created_at', 'updated_at')
        extra_kwargs = {
            'start_time': {'required': False},
            'end_time': {'required': False},
        }
    
    def validate_title(self, value):
        """Validate and sanitize title field."""
        if not value:
            raise serializers.ValidationError("Title is required")
        
        return self._validate_text_field(value, "Title", 200)
    
    def validate_start_time(self, value):
        """Validate start_time is timezone-aware."""
        return self._validate_timezone_aware(value, "start_time")
    
    def validate_end_time(self, value):
        """Validate end_time is timezone-aware."""
        return self._validate_timezone_aware(value, "end_time")
    
    def validate_description(self, value):
        """Validate and sanitize description field."""
        return self._validate_text_field(value, "Description", 10000)
    
    def validate(self, data):
        """Validate event data and handle timezone conversion."""
        is_all_day = data.get('is_all_day', False)
        event_date = data.get('date')
        start_time = data.get('start_time')
        end_time = data.get('end_time')
        
        # For partial updates, get existing values if not provided
        if self.instance:
            is_all_day = data.get('is_all_day', self.instance.is_all_day)
            if not start_time and not event_date:
                start_time = self.instance.start_time
            if not end_time and not event_date:
                end_time = self.instance.end_time
        else:
            # For new events, ensure is_all_day is explicitly set
            is_all_day = data.get('is_all_day', False)
        
        # Get user timezone from context
        user_tz = self._get_user_timezone()
        
        if is_all_day:
            # All-day event validation
            if event_date:  # Only validate if date is being set
                if start_time or end_time:
                    raise serializers.ValidationError("Cannot specify start_time/end_time for all-day events")
                
                # Convert date to UTC start/end times
                start_utc, end_utc = normalize_all_day(event_date, user_tz)
                data['start_time'] = start_utc
                data['end_time'] = end_utc
            elif not self.instance:  # Only require date for new all-day events
                raise serializers.ValidationError("Date is required for all-day events")
            
        else:
            # Timed event validation
            if not start_time or not end_time:
                raise serializers.ValidationError("start_time and end_time are required for timed events")
            
            if event_date:
                raise serializers.ValidationError("Cannot specify date for timed events")
            
            # Validate timezone awareness
            if not start_time.tzinfo:
                raise serializers.ValidationError("start_time must be timezone-aware")
            
            if not end_time.tzinfo:
                raise serializers.ValidationError("end_time must be timezone-aware")
            
            # Convert to UTC
            data['start_time'] = to_utc(start_time)
            data['end_time'] = to_utc(end_time)
            
            # Validate end > start
            if data['end_time'] <= data['start_time']:
                raise serializers.ValidationError("end_time must be after start_time")
        
        # Remove date field as it's not stored in the model
        data.pop('date', None)
        
        return data
    
    def get_start_time_local(self, obj):
        """Get start time in user's local timezone."""
        user_tz = self._get_user_timezone()
        return to_tz(obj.start_time, user_tz)
    
    def get_end_time_local(self, obj):
        """Get end time in user's local timezone."""
        user_tz = self._get_user_timezone()
        return to_tz(obj.end_time, user_tz)
    
    def create(self, validated_data):
        """Create event with owner set from request user."""
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            raise serializers.ValidationError("Authentication required")
        
        # Set owner from request user (ignore any client-supplied owner)
        validated_data['owner'] = request.user
        
        return super().create(validated_data)
    
    def update(self, instance, validated_data):
        """Update event, ensuring owner cannot be changed."""
        # Remove owner from validated_data to prevent changes
        validated_data.pop('owner', None)
        
        return super().update(instance, validated_data)
