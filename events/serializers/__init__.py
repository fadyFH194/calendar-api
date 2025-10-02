"""
Serializers package for the events app.

Provides modular serializer components for event management, invitations, and recurrence.
"""

# Import base classes
from .base import BaseEventSerializer

# Import event serializers
from .events import EventSerializer

# Import invitation serializers
from .invitations import (
    InvitationSerializer,
    InvitationCreateSerializer,
    InvitationRespondSerializer,
    EventAttendeeSerializer
)

# Import recurrence serializers
from .recurrence import (
    RecurrenceRuleSerializer,
    RecurrenceRuleCreateSerializer,
    EventSeriesSerializer,
    EventSeriesCreateSerializer,
    EventInstanceSerializer,
    EventExceptionCreateSerializer
)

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
