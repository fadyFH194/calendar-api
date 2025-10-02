"""
Main event API views.

Contains the primary EventViewSet and user profile view.
"""

from datetime import date, datetime
from zoneinfo import ZoneInfo
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError as DRFValidationError
from django.utils import timezone
from django.db.models import Q

from ..models import Event, EventAttendee
from ..serializers import EventSerializer
from ..services import create_event, update_event, delete_event, list_events
from ..ranges import day_range, week_range, month_range
from common.timezones import to_utc, parse_tz


class EventViewSet(viewsets.ModelViewSet):
    """
    ViewSet for event management with strong security defaults.
    
    Enforces user-scoped access, timezone handling, and delegates to service layer
    for business logic and transaction management.
    """
    
    permission_classes = [IsAuthenticated]
    serializer_class = EventSerializer
    
    def get_queryset(self):
        """
        Return events scoped to the authenticated user only.
        
        Security: Never allow cross-user access by scoping to request.user.id
        """
        return Event.objects.for_user(self.request.user.id).order_by_start()
    
    def get_serializer_context(self):
        """
        Add timezone context to serializer for local timezone display.
        """
        context = super().get_serializer_context()
        
        # Parse timezone from query parameter (already validated in list method)
        tz_param = self.request.query_params.get('tz')
        if tz_param:
            try:
                context['tz'] = parse_tz(tz_param)
            except ValueError:
                # This should not happen as validation is done in list method
                pass
        
        return context
    
    def create(self, request, *args, **kwargs):
        """
        Create a new event using the service layer.
        
        Security: Owner is always request.user, never from payload
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Delegate to service layer with enforced ownership
        event = create_event(owner=request.user, data=serializer.validated_data)
        
        # Return serialized result
        response_serializer = self.get_serializer(event)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
    
    def update(self, request, *args, **kwargs):
        """
        Update an event using the service layer.
        
        Security: Only owner can update, enforced by service layer
        """
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=kwargs.get('partial', False))
        serializer.is_valid(raise_exception=True)
        
        # Delegate to service layer with enforced ownership
        updated_event = update_event(event=instance, actor=request.user, data=serializer.validated_data)
        
        # Return serialized result
        response_serializer = self.get_serializer(updated_event)
        return Response(response_serializer.data)
    
    def destroy(self, request, *args, **kwargs):
        """
        Delete an event using the service layer.
        
        Security: Only owner can delete, enforced by service layer
        """
        instance = self.get_object()
        delete_event(event=instance, actor=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
    
    def list(self, request, *args, **kwargs):
        """
        List events with flexible time range filtering.
        
        Supports two query modes:
        1. start=<ISO-8601>&end=<ISO-8601> - Direct time range
        2. view=(day|week|month)&date=YYYY-MM-DD - Calendar view
        
        Security: All queries scoped to authenticated user
        """
        # Validate timezone parameter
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
        
        # Parse query parameters
        start_param = request.query_params.get('start')
        end_param = request.query_params.get('end')
        view_param = request.query_params.get('view')
        date_param = request.query_params.get('date')
        
        if start_param or end_param:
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
                
                # Get events using service layer
                events = list_events(owner=request.user, start=start_utc, end=end_utc)
                
            except ValueError as e:
                from rest_framework.exceptions import ValidationError
                raise ValidationError(f"Invalid datetime format: {e}")
        
        elif view_param and date_param:
            # Calendar view mode
            try:
                view_date = date.fromisoformat(date_param)
                
                # Get time ranges
                if view_param == 'day':
                    start_utc, end_utc = day_range(view_date, user_tz)
                elif view_param == 'week':
                    start_utc, end_utc = week_range(view_date, user_tz)
                elif view_param == 'month':
                    start_utc, end_utc = month_range(view_date.year, view_date.month, user_tz)
                else:
                    from rest_framework.exceptions import ValidationError
                    raise ValidationError("view must be one of: day, week, month")
                
                # Get events using service layer
                events = list_events(owner=request.user, start=start_utc, end=end_utc)
                
            except ValueError as e:
                from rest_framework.exceptions import ValidationError
                raise ValidationError(f"Invalid date format: {e}")
        
        else:
            # No time filtering - return all user events
            events = Event.objects.for_user(request.user.id).order_by_start()
        
        # Use standard DRF pagination
        page = self.paginate_queryset(events)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        # Serialize with context for local timezone display
        serializer = self.get_serializer(events, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def my(self, request):
        """
        List events for the current user (owned + invited).
        
        This is a custom action that provides the same functionality as the
        MyEventsView but as a ViewSet action for consistency.
        """
        from .my_events import MyEventsView
        
        # Delegate to MyEventsView for consistency
        my_events_view = MyEventsView()
        my_events_view.request = request
        my_events_view.format_kwarg = None
        
        return my_events_view.get(request)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_view(request):
    """
    Return current user profile information.
    
    Provides authenticated user details including timezone and computed fields.
    """
    from accounts.serializers import UserSerializer
    
    serializer = UserSerializer(request.user, context={'request': request})
    return Response(serializer.data)
