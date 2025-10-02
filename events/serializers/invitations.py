"""
Invitation and attendee serializers.

Provides serializers for invitation and attendee functionality.
"""

from rest_framework import serializers
from ..models import Invitation, EventAttendee


class InvitationSerializer(serializers.ModelSerializer):
    """
    Serializer for reading invitation data with nested event summary.
    """
    event = serializers.SerializerMethodField()
    
    class Meta:
        model = Invitation
        fields = ['id', 'event', 'invitee', 'status', 'sent_at', 'responded_at']
        read_only_fields = ['id', 'sent_at', 'responded_at']
    
    def get_event(self, obj):
        """Return minimal event summary."""
        event = obj.event
        return {
            'id': str(event.id),
            'title': event.title,
            'start_time': event.start_time,
            'end_time': event.end_time,
            'is_all_day': event.is_all_day,
            'owner': {
                'id': str(event.owner.id),
                'email': event.owner.email
            }
        }


class InvitationCreateSerializer(serializers.Serializer):
    """
    Serializer for creating invitations with email or ID input.
    """
    invitee_emails = serializers.ListField(
        child=serializers.EmailField(),
        required=False,
        allow_empty=False,
        help_text="List of email addresses to invite"
    )
    invitee_ids = serializers.ListField(
        child=serializers.UUIDField(),
        required=False,
        allow_empty=False,
        help_text="List of user IDs to invite"
    )
    
    def validate(self, data):
        """Validate that either emails or IDs are provided, not both."""
        emails = data.get('invitee_emails', [])
        ids = data.get('invitee_ids', [])
        
        if not emails and not ids:
            raise serializers.ValidationError(
                "Either invitee_emails or invitee_ids must be provided"
            )
        
        if emails and ids:
            raise serializers.ValidationError(
                "Provide either invitee_emails or invitee_ids, not both"
            )
        
        return data
    
    def validate_invitee_emails(self, value):
        """Validate that all emails correspond to existing users."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        existing_users = User.objects.filter(email__in=value)
        existing_emails = set(existing_users.values_list('email', flat=True))
        
        missing_emails = set(value) - existing_emails
        if missing_emails:
            raise serializers.ValidationError(
                f"Users not found for emails: {', '.join(missing_emails)}"
            )
        
        return value
    
    def validate_invitee_ids(self, value):
        """Validate that all IDs correspond to existing users."""
        from django.contrib.auth import get_user_model
        User = get_user_model()
        
        existing_users = User.objects.filter(id__in=value)
        existing_ids = set(str(user.id) for user in existing_users)
        
        missing_ids = set(str(v) for v in value) - existing_ids
        if missing_ids:
            raise serializers.ValidationError(
                f"Users not found for IDs: {', '.join(missing_ids)}"
            )
        
        return value


class InvitationRespondSerializer(serializers.Serializer):
    """
    Serializer for responding to invitations.
    """
    status = serializers.ChoiceField(
        choices=['ACCEPTED', 'DECLINED', 'MAYBE'],
        help_text="Response status"
    )
    
    def validate_status(self, value):
        """Validate response status."""
        if value not in ['ACCEPTED', 'DECLINED', 'MAYBE']:
            raise serializers.ValidationError(
                "Status must be one of: ACCEPTED, DECLINED, MAYBE"
            )
        return value


class EventAttendeeSerializer(serializers.ModelSerializer):
    """
    Serializer for reading attendee data with user information.
    """
    user = serializers.SerializerMethodField()
    
    class Meta:
        model = EventAttendee
        fields = ['id', 'user', 'status', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_user(self, obj):
        """Return user information."""
        user = obj.user
        return {
            'id': str(user.id),
            'email': user.email,
            'first_name': getattr(user, 'first_name', ''),
            'last_name': getattr(user, 'last_name', ''),
            'timezone': user.timezone
        }
