"""
L3 Recurrence API views.

Provides REST endpoints for recurring event series management.
All endpoints require authentication and respect owner-only access patterns.
"""

from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import LimitOffsetPagination
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError as DRFValidationError

from .base import BaseEventAPIView, BasePaginatedAPIView
from ..models import EventSeries
from ..serializers import (
    EventSeriesCreateSerializer, EventSeriesSerializer, 
    EventExceptionCreateSerializer, EventInstanceSerializer
)
from ..services import (
    create_event_series, list_series_instances, list_user_instances,
    create_exception, split_series_this_and_future, delete_series
)
from ..exceptions import NotOwnerError
from common.timezones import parse_tz


class SeriesCreateView(BaseEventAPIView):
    """
    Create a new event series.
    
    POST /api/series/
    """
    
    def post(self, request):
        """Create a new event series."""
        serializer = EventSeriesCreateSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        
        try:
            series = create_event_series(
                owner=request.user,
                master_event_data=serializer.validated_data['master_event'],
                rule_data=serializer.validated_data['rule']
            )
            
            response_serializer = EventSeriesSerializer(series)
            return Response(response_serializer.data, status=status.HTTP_201_CREATED)
            
        except DRFValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)


class SeriesDetailView(BaseEventAPIView):
    """
    Get a specific event series.
    
    GET /api/series/{series_id}/
    """
    
    def get(self, request, series_id):
        """Get series details (owner-only)."""
        series = get_object_or_404(EventSeries, id=series_id)
        
        # Owner-only access
        if series.owner != request.user:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": "Only series owner can view this series"}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = EventSeriesSerializer(series)
        return Response(serializer.data)


class SeriesInstancesView(BasePaginatedAPIView):
    """
    List instances for a specific series.
    
    GET /api/series/{series_id}/instances/
    """
    
    def get(self, request, series_id):
        """List series instances (owner-only)."""
        series = get_object_or_404(EventSeries, id=series_id)
        
        # Owner-only access
        if series.owner != request.user:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": "Only series owner can view series instances"}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Parse query parameters
        start_param = request.query_params.get('start')
        end_param = request.query_params.get('end')
        tz_param = request.query_params.get('tz')
        
        if not start_param or not end_param:
            return Response(
                {"error": {"type": "ValidationError", "detail": "Both start and end parameters are required"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Parse datetime parameters
            start_dt = datetime.fromisoformat(start_param.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_param.replace('Z', '+00:00'))
            
            # Validate timezone awareness
            if not start_dt.tzinfo or not end_dt.tzinfo:
                return Response(
                    {"error": {"type": "ValidationError", "detail": "start and end times must be timezone-aware"}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Validate range
            if start_dt >= end_dt:
                return Response(
                    {"error": {"type": "ValidationError", "detail": "start time must be before end time"}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Parse timezone for localization
            user_tz = None
            if tz_param:
                try:
                    user_tz = parse_tz(tz_param)
                except ValueError:
                    return Response(
                        {"error": {"type": "ValidationError", "detail": "Invalid timezone"}},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Get instances
            instances = list_series_instances(series=series, start=start_dt, end=end_dt)
            
            # Serialize instances
            serializer = EventInstanceSerializer(instances, many=True, context={'tz': user_tz})
            
            # Apply pagination
            page = self.paginate_queryset(serializer.data)
            if page is not None:
                return self.get_paginated_response(page)
            
            return Response(serializer.data)
            
        except ValueError as e:
            return Response(
                {"error": {"type": "ValidationError", "detail": f"Invalid datetime format: {e}"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        except DRFValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)


class SeriesExceptionsView(BaseEventAPIView):
    """
    Create exceptions for a series.
    
    POST /api/series/{series_id}/exceptions/
    """
    
    def post(self, request, series_id):
        """Create or replace an exception (owner-only)."""
        series = get_object_or_404(EventSeries, id=series_id)
        
        # Owner-only access
        if series.owner != request.user:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": "Only series owner can create exceptions"}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        serializer = EventExceptionCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            exception = create_exception(
                series=series,
                actor=request.user,
                data=serializer.validated_data
            )
            
            return Response({
                "status": "ok",
                "type": exception.type,
                "occurrence_start": exception.occurrence_start.isoformat(),
                "exception_id": str(exception.id)
            })
            
        except NotOwnerError as e:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": str(e)}},
                status=status.HTTP_403_FORBIDDEN
            )
        except DRFValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)


class SeriesSplitView(BaseEventAPIView):
    """
    Split a series "this and future".
    
    POST /api/series/{series_id}/split/
    """
    
    def post(self, request, series_id):
        """Split series at occurrence (owner-only)."""
        series = get_object_or_404(EventSeries, id=series_id)
        
        # Owner-only access
        if series.owner != request.user:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": "Only series owner can split series"}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Parse occurrence_start
        occurrence_start = request.data.get('occurrence_start')
        if not occurrence_start:
            return Response(
                {"error": {"type": "ValidationError", "detail": "occurrence_start is required"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            if isinstance(occurrence_start, str):
                occurrence_start = datetime.fromisoformat(occurrence_start.replace('Z', '+00:00'))
            
            if not occurrence_start.tzinfo:
                return Response(
                    {"error": {"type": "ValidationError", "detail": "occurrence_start must be timezone-aware"}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get optional new master and rule data
            new_master_data = request.data.get('new_master')
            new_rule_data = request.data.get('new_rule')
            
            # Split the series
            old_series, new_series = split_series_this_and_future(
                series=series,
                actor=request.user,
                occurrence_start=occurrence_start,
                new_master_data=new_master_data,
                new_rule_data=new_rule_data
            )
            
            return Response({
                "old_series_id": str(old_series.id),
                "new_series_id": str(new_series.id)
            })
            
        except ValueError as e:
            return Response(
                {"error": {"type": "ValidationError", "detail": f"Invalid datetime format: {e}"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        except NotOwnerError as e:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": str(e)}},
                status=status.HTTP_403_FORBIDDEN
            )
        except DRFValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)


class SeriesDeleteView(BaseEventAPIView):
    """
    Delete an event series.
    
    DELETE /api/series/{series_id}/
    """
    
    def delete(self, request, series_id):
        """Delete series (owner-only)."""
        series = get_object_or_404(EventSeries, id=series_id)
        
        # Owner-only access
        if series.owner != request.user:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": "Only series owner can delete series"}},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            delete_series(series=series, actor=request.user)
            return Response(status=status.HTTP_204_NO_CONTENT)
            
        except NotOwnerError as e:
            return Response(
                {"error": {"type": "NotOwnerError", "detail": str(e)}},
                status=status.HTTP_403_FORBIDDEN
            )


class AllInstancesView(BasePaginatedAPIView):
    """
    List all instances for the current user (owned ∪ invited series).
    
    GET /api/events/instances/
    """
    
    def get(self, request):
        """List all user instances."""
        # Parse query parameters
        start_param = request.query_params.get('start')
        end_param = request.query_params.get('end')
        tz_param = request.query_params.get('tz')
        
        if not start_param or not end_param:
            return Response(
                {"error": {"type": "ValidationError", "detail": "Both start and end parameters are required"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Parse datetime parameters
            start_dt = datetime.fromisoformat(start_param.replace('Z', '+00:00'))
            end_dt = datetime.fromisoformat(end_param.replace('Z', '+00:00'))
            
            # Validate timezone awareness
            if not start_dt.tzinfo or not end_dt.tzinfo:
                return Response(
                    {"error": {"type": "ValidationError", "detail": "start and end times must be timezone-aware"}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Validate range
            if start_dt >= end_dt:
                return Response(
                    {"error": {"type": "ValidationError", "detail": "start time must be before end time"}},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Parse timezone for localization
            user_tz = None
            if tz_param:
                try:
                    user_tz = parse_tz(tz_param)
                except ValueError:
                    return Response(
                        {"error": {"type": "ValidationError", "detail": "Invalid timezone"}},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            # Get all user instances
            instances = list_user_instances(user=request.user, start=start_dt, end=end_dt)
            
            # Serialize instances
            serializer = EventInstanceSerializer(instances, many=True, context={'tz': user_tz})
            
            # Apply pagination
            page = self.paginate_queryset(serializer.data)
            if page is not None:
                return self.get_paginated_response(page)
            
            return Response(serializer.data)
            
        except ValueError as e:
            return Response(
                {"error": {"type": "ValidationError", "detail": f"Invalid datetime format: {e}"}},
                status=status.HTTP_400_BAD_REQUEST
            )
        except DRFValidationError as e:
            return Response(e.detail, status=status.HTTP_400_BAD_REQUEST)
