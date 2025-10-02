"""
Admin configuration for the accounts app.

Provides customized admin interface for the User model with timezone display and filtering.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """
    Custom admin configuration for User model.
    
    Extends UserAdmin to include timezone field in list display and filtering.
    """
    
    # Display fields in the admin list view
    list_display = (
        "id", 
        "email", 
        "username", 
        "is_active", 
        "is_staff", 
        "timezone", 
        "date_joined"
    )
    
    # Fields to search by in the admin interface
    search_fields = ("email", "username")
    
    # Fields to filter by in the admin interface
    list_filter = ("is_active", "is_staff", "timezone", "date_joined")
    
    # Ordering for the list view
    ordering = ("-date_joined",)
    
    # Fieldsets for the user edit form
    fieldsets = UserAdmin.fieldsets + (
        ("Timezone", {"fields": ("timezone",)}),
    )
    
    # Add timezone to the add form fieldsets
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Timezone", {"fields": ("timezone",)}),
    )