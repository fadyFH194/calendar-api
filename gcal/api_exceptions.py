"""
Global API exception handler for consistent error responses.

Provides a unified error response format across all API endpoints with proper
HTTP status codes and security-conscious error messages.
"""

from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from events.exceptions import NotOwnerError, BadRangeError


def drf_exception_handler(exc, context):
    """
    Custom exception handler that returns consistent JSON error responses.
    
    Args:
        exc: The exception that was raised
        context: The context in which the exception occurred
        
    Returns:
        Response: JSON error response with consistent format
    """
    # Get the standard error response from DRF
    response = exception_handler(exc, context)
    
    if response is not None:
        # Customize the response format
        custom_response_data = {
            "error": {
                "type": exc.__class__.__name__,
                "detail": str(exc.detail) if hasattr(exc, 'detail') else str(exc),
            }
        }
        
        # Add field-specific errors for ValidationError
        if isinstance(exc, ValidationError) and hasattr(exc, 'detail') and isinstance(exc.detail, dict):
            custom_response_data["error"]["fields"] = exc.detail
        
        # Handle specific domain exceptions
        if isinstance(exc, NotOwnerError):
            custom_response_data["error"]["detail"] = "You do not have permission to modify this resource."
            response.status_code = status.HTTP_403_FORBIDDEN
        elif isinstance(exc, BadRangeError):
            custom_response_data["error"]["detail"] = str(exc)
            response.status_code = status.HTTP_400_BAD_REQUEST
        
        response.data = custom_response_data
        return response
    
    # Handle unexpected exceptions (fallback to 500)
    return Response(
        {
            "error": {
                "type": "InternalServerError",
                "detail": "An unexpected error occurred. Please try again later."
            }
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR
    )
