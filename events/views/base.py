"""
Base view classes for event-related API endpoints.

Provides common functionality for authentication, pagination, and error handling.
"""

from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.pagination import LimitOffsetPagination


class BaseEventAPIView(APIView):
    """
    Base API view for event-related endpoints.
    
    Provides common authentication and error handling patterns.
    """
    permission_classes = [IsAuthenticated]


class BasePaginatedAPIView(BaseEventAPIView):
    """
    Base API view with pagination support.
    
    Provides common pagination methods for list endpoints.
    """
    
    def paginate_queryset(self, queryset):
        """Paginate queryset using DRF pagination."""
        paginator = LimitOffsetPagination()
        page = paginator.paginate_queryset(queryset, self.request, view=self)
        if page is not None:
            # Store the paginator instance for later use
            self._paginator = paginator
        return page
    
    def get_paginated_response(self, data):
        """Get paginated response."""
        if hasattr(self, '_paginator'):
            return self._paginator.get_paginated_response(data)
        else:
            # Fallback if pagination wasn't used
            paginator = LimitOffsetPagination()
            return paginator.get_paginated_response(data)
