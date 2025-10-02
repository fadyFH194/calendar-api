"""
Admin configuration for the events app.

Provides comprehensive admin interface for Event model with filtering and search capabilities.
"""

from django.contrib import admin
from .models import Event, Invitation, EventAttendee, RecurrenceRule, EventSeries, EventException


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """
    Admin configuration for Event model.
    
    Provides comprehensive list display, filtering, and search capabilities
    for efficient event management in the admin interface.
    """
    
    # Display fields in the admin list view
    list_display = (
        "title",
        "owner",
        "start_time",
        "end_time",
        "is_all_day",
        "created_at"
    )
    
    # Fields to filter by in the admin interface
    list_filter = (
        "is_all_day",
        "created_at",
        "owner"
    )
    
    # Fields to search by in the admin interface
    search_fields = (
        "title",
        "description",
        "owner__email"
    )
    
    # Date hierarchy for easy navigation
    date_hierarchy = "start_time"
    
    # Ordering for the list view
    ordering = ("-start_time",)
    
    # Fieldsets for the event edit form
    fieldsets = (
        ("Event Details", {
            "fields": ("title", "description", "is_all_day")
        }),
        ("Timing", {
            "fields": ("start_time", "end_time")
        }),
        ("Metadata", {
            "fields": ("owner", "created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    
    # Read-only fields
    readonly_fields = ("created_at", "updated_at")
    
    # Autocomplete for owner field
    autocomplete_fields = ("owner",)


@admin.register(Invitation)
class InvitationAdmin(admin.ModelAdmin):
    """Admin interface for event invitations."""
    
    list_display = [
        'invitee_email',
        'event_title',
        'status',
        'sent_at',
        'responded_at'
    ]
    
    list_filter = [
        'status',
        'sent_at',
        'responded_at'
    ]
    
    search_fields = [
        'event__title',
        'invitee__email'
    ]
    
    readonly_fields = [
        'id',
        'sent_at',
        'responded_at',
        'created_at',
        'updated_at'
    ]
    
    def invitee_email(self, obj):
        """Display invitee email."""
        return obj.invitee.email
    invitee_email.short_description = 'Invitee Email'
    
    def event_title(self, obj):
        """Display event title."""
        return obj.event.title
    event_title.short_description = 'Event Title'


@admin.register(EventAttendee)
class EventAttendeeAdmin(admin.ModelAdmin):
    """Admin interface for event attendees."""
    
    list_display = [
        'user_email',
        'event_title',
        'status',
        'created_at'
    ]
    
    list_filter = [
        'status',
        'created_at'
    ]
    
    search_fields = [
        'event__title',
        'user__email'
    ]
    
    readonly_fields = [
        'id',
        'created_at',
        'updated_at'
    ]
    
    def user_email(self, obj):
        """Display user email."""
        return obj.user.email
    user_email.short_description = 'User Email'
    
    def event_title(self, obj):
        """Display event title."""
        return obj.event.title
    event_title.short_description = 'Event Title'


@admin.register(RecurrenceRule)
class RecurrenceRuleAdmin(admin.ModelAdmin):
    """Admin interface for recurrence rules."""
    
    list_display = [
        'freq',
        'interval',
        'byweekday',
        'count',
        'until',
        'wkst'
    ]
    
    list_filter = [
        'freq',
        'interval',
        'wkst'
    ]
    
    search_fields = [
        'freq'
    ]
    
    readonly_fields = [
        'id',
        'created_at',
        'updated_at'
    ]


@admin.register(EventSeries)
class EventSeriesAdmin(admin.ModelAdmin):
    """Admin interface for event series."""
    
    list_display = [
        'master_event_title',
        'owner_email',
        'rule_freq',
        'created_at'
    ]
    
    list_filter = [
        'rule__freq',
        'created_at'
    ]
    
    search_fields = [
        'master_event__title',
        'owner__email'
    ]
    
    readonly_fields = [
        'id',
        'created_at',
        'updated_at'
    ]
    
    def master_event_title(self, obj):
        """Display master event title."""
        return obj.master_event.title
    master_event_title.short_description = 'Master Event'
    
    def owner_email(self, obj):
        """Display owner email."""
        return obj.owner.email
    owner_email.short_description = 'Owner'
    
    def rule_freq(self, obj):
        """Display rule frequency."""
        return obj.rule.freq
    rule_freq.short_description = 'Frequency'


@admin.register(EventException)
class EventExceptionAdmin(admin.ModelAdmin):
    """Admin interface for event exceptions."""
    
    list_display = [
        'series_title',
        'type',
        'occurrence_start',
        'created_at'
    ]
    
    list_filter = [
        'type',
        'occurrence_start',
        'created_at'
    ]
    
    search_fields = [
        'series__master_event__title',
        'occurrence_start'
    ]
    
    readonly_fields = [
        'id',
        'created_at',
        'updated_at'
    ]
    
    def series_title(self, obj):
        """Display series title."""
        return obj.series.master_event.title
    series_title.short_description = 'Series'
