"""
Event serializers for the events app.

This module provides backward compatibility by importing all serializers from the new modular structure.
The actual serializer implementations are now in the serializers/ package for better organization.
"""

# Import all serializers from the new modular structure
from .serializers import (
    # Base classes
    BaseEventSerializer,
    # Event serializers
    EventSerializer,
    # Invitation serializers
    InvitationSerializer,
    InvitationCreateSerializer,
    InvitationRespondSerializer,
    EventAttendeeSerializer,
    # Recurrence serializers
    RecurrenceRuleSerializer,
    RecurrenceRuleCreateSerializer,
    EventSeriesSerializer,
    EventSeriesCreateSerializer,
    EventInstanceSerializer,
    EventExceptionCreateSerializer
)

# Maintain backward compatibility
__all__ = [
    # Base classes
    'BaseEventSerializer',
    # Event serializers
    'EventSerializer',
    # Invitation serializers
    'InvitationSerializer',
    'InvitationCreateSerializer',
    'InvitationRespondSerializer',
    'EventAttendeeSerializer',
    # Recurrence serializers
    'RecurrenceRuleSerializer',
    'RecurrenceRuleCreateSerializer',
    'EventSeriesSerializer',
    'EventSeriesCreateSerializer',
    'EventInstanceSerializer',
    'EventExceptionCreateSerializer',
]
