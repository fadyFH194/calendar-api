"""
Health check endpoint for the gcal application.

Provides a simple health check endpoint that returns the service status.
"""

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status


@api_view(['GET'])
def health_check(request):
    """
    Health check endpoint.
    
    Returns:
        Response: JSON response with status "ok"
    """
    return Response({'status': 'ok'}, status=status.HTTP_200_OK)
