"""
Management command to seed events for manual QA testing.

Creates a variety of all-day and timed events across different days
to facilitate manual testing and demonstration.
"""

from datetime import date, datetime, timedelta, timezone
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from django.utils import timezone as django_timezone
from test_utils.factories import make_event

User = get_user_model()


class Command(BaseCommand):
    """
    Management command to seed events for a user.
    
    Creates a mix of all-day and timed events across different days
    to provide comprehensive test data for manual QA.
    """
    
    help = 'Seed events for a user to facilitate manual testing'
    
    def add_arguments(self, parser):
        """Add command line arguments."""
        parser.add_argument(
            '--email',
            type=str,
            required=True,
            help='Email address of the user to seed events for'
        )
        parser.add_argument(
            '--invite',
            type=str,
            help='Comma-separated list of emails to invite to events'
        )
    
    def handle(self, *args, **options):
        """Handle the command execution."""
        email = options['email']
        
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            raise CommandError(f'User with email "{email}" does not exist')
        
        # Clear existing events for this user
        user.events.all().delete()
        
        # Get user timezone
        try:
            from common.timezones import parse_tz
            user_tz = parse_tz(user.timezone)
        except ValueError:
            user_tz = timezone.utc
        
        # Create 3 all-day events across different days (including weekend)
        all_day_dates = [
            date(2025, 1, 1),   # New Year's Day (Wednesday)
            date(2025, 1, 4),   # Saturday
            date(2025, 1, 6),   # Monday
        ]
        
        all_day_titles = [
            "New Year's Day",
            "Weekend Project",
            "Monday Planning"
        ]
        
        for event_date, title in zip(all_day_dates, all_day_titles):
            make_event(
                owner=user,
                title=title,
                is_all_day=True,
                date=event_date
            )
        
        # Create 6 timed events across the next 10 days
        base_date = date.today()
        timed_events = [
            {"title": "Morning Standup", "hour": 9, "duration": 0.5},
            {"title": "Client Meeting", "hour": 14, "duration": 1.0},
            {"title": "Code Review", "hour": 10, "duration": 1.5},
            {"title": "Team Retro", "hour": 16, "duration": 1.0},
            {"title": "Design Session", "hour": 11, "duration": 2.0},
            {"title": "Sprint Planning", "hour": 13, "duration": 2.5},
        ]
        
        for i, event_data in enumerate(timed_events):
            # Spread events across different days
            event_date = base_date + timedelta(days=i % 10)
            
            # Create timezone-aware datetime
            start_time = datetime.combine(
                event_date,
                datetime.min.time().replace(hour=event_data["hour"])
            ).replace(tzinfo=user_tz)
            
            end_time = start_time + timedelta(hours=event_data["duration"])
            
            make_event(
                owner=user,
                title=event_data["title"],
                start=start_time,
                end=end_time
            )
        
        # Print summary
        self._print_summary(user)
        
        # Handle invitations if --invite flag provided
        invite_emails = options.get('invite')
        if invite_emails:
            self._send_invitations(user, invite_emails)
    
    def _print_summary(self, user):
        """Print a compact summary of seeded events."""
        events = user.events.all().order_by('start_time')
        
        # Group events by date
        events_by_date = {}
        for event in events:
            if event.is_all_day:
                event_date = event.start_time.date()
            else:
                event_date = event.start_time.astimezone(timezone.utc).date()
            
            if event_date not in events_by_date:
                events_by_date[event_date] = {'all_day': 0, 'timed': 0}
            
            if event.is_all_day:
                events_by_date[event_date]['all_day'] += 1
            else:
                events_by_date[event_date]['timed'] += 1
        
        # Print summary
        total_events = events.count()
        self.stdout.write(
            self.style.SUCCESS(f'Seeded {total_events} events for {user.email}')
        )
        
        # Print table header
        self.stdout.write('\nDate       | All-day | Timed')
        self.stdout.write('-' * 30)
        
        # Print each date's counts
        for event_date in sorted(events_by_date.keys()):
            counts = events_by_date[event_date]
            self.stdout.write(
                f'{event_date} | {counts["all_day"]:7} | {counts["timed"]:5}'
            )
    
    def _send_invitations(self, user, invite_emails_str):
        """Send invitations to the specified emails for all created events."""
        from events.services import send_invitations
        
        # Parse comma-separated emails
        invite_emails = [email.strip() for email in invite_emails_str.split(',') if email.strip()]
        
        if not invite_emails:
            self.stdout.write(self.style.WARNING('No valid emails provided for invitations'))
            return
        
        # Get all events created for this user
        events = user.events.all()
        
        if not events.exists():
            self.stdout.write(self.style.WARNING('No events found to invite users to'))
            return
        
        self.stdout.write(f'\nSending invitations to: {", ".join(invite_emails)}')
        self.stdout.write('-' * 50)
        
        # Send invitations for each event
        for event in events:
            try:
                result = send_invitations(
                    event=event,
                    actor=user,
                    invitee_emails=invite_emails
                )
                
                # Print per-event summary
                self.stdout.write(
                    f'Event "{event.title}" ({event.id}): '
                    f'invited={result["created"]} updated={result["updated"]} '
                    f'skipped={result["skipped"]}'
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Failed to send invitations for event "{event.title}": {e}')
                )
