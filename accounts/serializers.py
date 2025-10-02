"""
User serializers for the accounts app.

Provides DRF serializers for user data with computed fields and proper field selection.
"""

from rest_framework import serializers
from .models import User


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for User model with computed name field.
    
    Provides read-only access to user data with a computed 'name' field
    that combines first_name and last_name.
    """
    
    # Computed field that combines first_name and last_name
    name = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "name", "timezone")
        read_only_fields = ("id",)
    
    def get_name(self, obj):
        """
        Compute the full name from first_name and last_name.
        
        Args:
            obj: User instance
            
        Returns:
            str: Combined name with extra whitespace stripped
        """
        return f"{obj.first_name or ''} {obj.last_name or ''}".strip()
