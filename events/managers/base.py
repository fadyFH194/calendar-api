"""
Base manager classes for common functionality.

Provides shared patterns for custom managers and querysets.
"""

from django.db import models
from django.core.exceptions import ValidationError


class BaseQuerySet(models.QuerySet):
    """
    Base QuerySet with common functionality.
    
    Provides shared patterns for custom querysets.
    """
    
    def for_user(self, user_id):
        """
        Filter by user (generic implementation).
        
        Args:
            user_id: UUID of the user to filter by
            
        Returns:
            QuerySet: Objects for the specified user
        """
        # This is a generic implementation that can be overridden
        # by subclasses that have different field names
        if hasattr(self.model, 'owner_id'):
            return self.filter(owner_id=user_id)
        elif hasattr(self.model, 'user_id'):
            return self.filter(user_id=user_id)
        elif hasattr(self.model, 'invitee_id'):
            return self.filter(invitee_id=user_id)
        else:
            raise NotImplementedError("Model does not have a user-related field")


class BaseManager(models.Manager.from_queryset(BaseQuerySet)):
    """
    Base manager with common functionality.
    
    Provides shared patterns for custom managers.
    """
    pass
