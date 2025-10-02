"""
Events app configuration.

Manages calendar events with UTC storage, owner scoping, and efficient overlap queries.
"""

from django.apps import AppConfig


class EventsConfig(AppConfig):
    """Configuration for the events app."""
    
    default_auto_field = "django.db.models.BigAutoField"
    name = "events"
    verbose_name = "Events"
