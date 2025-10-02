"""
My Events view for combined owned + invited events.

Provides a unified view of events the user owns or is invited to.
"""

from rest_framework import status
from rest_framework.response import Response
from django.db.models import Q
from zoneinfo import ZoneInfo

from .base import BasePaginatedAPIView
from ..models import Event, EventAttendee
from ..serializers import EventSerializer
from ..services import list_events
from common.timezones import parse_tz, to_utc
from datetime import datetime, date


class MyEventsView(BasePaginatedAPIView):
    """
    List events for the current user (owned + invited).
    
    GET /api/events/my/
    """
    
    def get(self, request):
        """List events for the current user (owned + invited)."""
        # Parse timezone parameter
        tz_param = request.query_params.get('tz')
        if tz_param:
            try:
                parse_tz(tz_param)
            except ValueError:
                from rest_framework.exceptions import ValidationError
                raise ValidationError({"tz": "Invalid timezone"})
        
        # Get timezone for user (fallback to UTC)
        try:
            user_tz = parse_tz(request.user.timezone)
        except ValueError:
            user_tz = ZoneInfo('UTC')
        
        # Parse query parameters (same as L1 list)
        start_param = request.query_params.get('start')
        end_param = request.query_params.get('end')
        view_param = request.query_params.get('view')
        date_param = request.query_params.get('date')
        
        events = None
        
        if start_param or end_param:
            events = self._handle_time_range_query(request, start_param, end_param)
        elif view_param and date_param:
            events = self._handle_calendar_view_query(request, view_param, date_param, user_tz)
        else:
            events = self._handle_no_filter_query(request)
        
        # Use standard DRF pagination
        page = self.paginate_queryset(events)
        if page is not None:
            serializer = EventSerializer(page, many=True, context=self.get_serializer_context())
            return self.get_paginated_response(serializer.data)
        
        # Serialize with context for local timezone display
        serializer = EventSerializer(events, many=True, context=self.get_serializer_context())
        return Response(serializer.data)
    
    def _handle_time_range_query(self, request, start_param, end_param):
        """Handle direct time range queries."""
        # Direct time range mode - both parameters required
        if not start_param or not end_param:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Both start and end parameters are required for time range queries")
        
        try:
            # Handle Z suffix and ensure proper timezone format
            start_param = start_param.replace('Z', '+00:00')
            end_param = end_param.replace('Z', '+00:00')
            start_dt = datetime.fromisoformat(start_param)
            end_dt = datetime.fromisoformat(end_param)
            
            # Validate timezone awareness
            if not start_dt.tzinfo or not end_dt.tzinfo:
                from rest_framework.exceptions import ValidationError
                raise ValidationError("start and end times must be timezone-aware")
            
            # Validate range
            if start_dt >= end_dt:
                from rest_framework.exceptions import ValidationError
                raise ValidationError("start time must be before end time")
            
            # Convert to UTC and query
            start_utc = to_utc(start_dt)
            end_utc = to_utc(end_dt)
            
            return self._get_combined_events(request.user, start_utc, end_utc)
            
        except ValueError as e:
            from rest_framework.exceptions import ValidationError
            raise ValidationError(f"Invalid datetime format: {e}")
    
    def _handle_calendar_view_query(self, request, view_param, date_param, user_tz):
        """Handle calendar view queries (day, week, month)."""
        try:
            view_date = date.fromisoformat(date_param)
            
            # Get time ranges (same as L1)
            if view_param == 'day':
                from common.timezones import day_range
                start_utc, end_utc = day_range(view_date, user_tz)
            elif view_param == 'week':
                from common.timezones import week_range
                start_utc, end_utc = week_range(view_date, user_tz)
            elif view_param == 'month':
                from common.timezones import month_range
                start_utc, end_utc = month_range(view_date.year, view_date.month, user_tz)
            else:
                from rest_framework.exceptions import ValidationError
                raise ValidationError("view must be one of: day, week, month")
            
            return self._get_combined_events(request.user, start_utc, end_utc)
            
        except ValueError as e:
            from rest_framework.exceptions import ValidationError
            raise ValidationError(f"Invalid date format: {e}")
    
    def _handle_no_filter_query(self, request):
        """Handle queries without time filtering."""
        # No time filtering - return all user events (owned + invited)
        owned_events = Event.objects.for_user(request.user.id)
        attendee_event_ids = EventAttendee.objects.for_user(request.user.id).values_list("event_id", flat=True)
        
        return Event.objects.filter(
            Q(owner=request.user) | Q(id__in=attendee_event_ids)
        ).order_by_start().distinct()
    
    def _get_combined_events(self, user, start_utc, end_utc):
        """Get combined owned + invited events for a time range."""
        # Get owned events
        owned_events = list_events(owner=user, start=start_utc, end=end_utc)
        
        # Get attendee event IDs
        attendee_event_ids = EventAttendee.objects.for_user(user.id).values_list("event_id", flat=True)
        
        # Get invited events
        invited_events = Event.objects.filter(
            id__in=attendee_event_ids
        ).overlapping(start_utc, end_utc).order_by_start()
        
        # Combine and deduplicate
        return Event.objects.filter(
            Q(id__in=[e.id for e in owned_events]) | Q(id__in=attendee_event_ids)
        ).overlapping(start_utc, end_utc).order_by_start().distinct()
    
    def get_serializer_context(self):
        """Add timezone context to serializer for local timezone display."""
        context = {'request': self.request}
        
        # Parse timezone from query parameter (already validated in get method)
        tz_param = self.request.query_params.get('tz')
        if tz_param:
            try:
                context['tz'] = parse_tz(tz_param)
            except ValueError:
                pass
        
        return context
