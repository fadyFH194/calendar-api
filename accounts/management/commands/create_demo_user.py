"""
Management command to create or update demo users safely.

Provides a secure way to create demo users without hardcoding password hashes.
"""

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from accounts.validators import validate_timezone


class Command(BaseCommand):
    """
    Management command to create or update demo users.
    
    Safely creates or updates a user with the provided credentials.
    If the user exists, updates password and timezone; otherwise creates new user.
    """
    
    help = 'Create or update a demo user with the specified credentials'
    
    def add_arguments(self, parser):
        """Add command line arguments."""
        parser.add_argument(
            '--email',
            type=str,
            required=True,
            help='Email address for the user'
        )
        parser.add_argument(
            '--password',
            type=str,
            required=True,
            help='Password for the user'
        )
        parser.add_argument(
            '--timezone',
            type=str,
            default='UTC',
            help='IANA timezone for the user (default: UTC)'
        )
        parser.add_argument(
            '--first-name',
            type=str,
            default='',
            help='First name for the user'
        )
        parser.add_argument(
            '--last-name',
            type=str,
            default='',
            help='Last name for the user'
        )
    
    def handle(self, *args, **options):
        """Handle the command execution."""
        User = get_user_model()
        
        email = options['email']
        password = options['password']
        timezone = options['timezone']
        first_name = options['first_name']
        last_name = options['last_name']
        
        # Validate timezone
        try:
            validate_timezone(timezone)
        except Exception as e:
            raise CommandError(f'Invalid timezone: {e}')
        
        # Check if user exists
        try:
            user = User.objects.get(email=email)
            # Update existing user
            user.set_password(password)
            user.timezone = timezone
            user.first_name = first_name
            user.last_name = last_name
            user.save()
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Updated user: {user.id} - {user.email}'
                )
            )
        except User.DoesNotExist:
            # Create new user
            user = User.objects.create_user(
                username=email,  # Use email as username for simplicity
                email=email,
                password=password,
                timezone=timezone,
                first_name=first_name,
                last_name=last_name,
                is_active=True
            )
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Created user: {user.id} - {user.email}'
                )
            )
