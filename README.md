# GCal - Django Calendar API

A production-ready calendar API built with Django 5, Django REST Framework, and PostgreSQL. Features comprehensive event management, timezone-aware operations, secure authentication, and extensive testing across three feature levels.

## Features

### Level 1: Core Events
- ✅ **Event Management**: Create, read, update, delete events
- ✅ **Timezone Support**: Full timezone awareness with DST handling
- ✅ **Calendar Views**: Day, week, month views with flexible filtering
- ✅ **Authentication**: Token-based security
- ✅ **Pagination**: Efficient data loading with configurable limits

### Level 2: Invitations & Collaboration
- ✅ **Event Invitations**: Send invitations by email or user ID
- ✅ **Attendee Management**: Track invitation responses (PENDING, ACCEPTED, DECLINED, MAYBE)
- ✅ **Combined Views**: See owned + invited events via `/api/events/my/`
- ✅ **Idempotent Operations**: Safe re-invitations and response handling

### Level 3: Recurring Events
- ✅ **Event Series**: Create recurring event patterns (daily, weekly, monthly, yearly)
- ✅ **Hybrid Engine**: On-the-fly computation with materialized exceptions
- ✅ **Exception Handling**: Modify or cancel specific occurrences
- ✅ **Series Management**: Split "this and future" functionality
- ✅ **Cross-User Visibility**: Invited users can see series instances

## Quick Start

### Option 1: Docker (Recommended)

For consistent environment across all devices:

#### Quick Setup (Handles All Issues)
```bash
# Clone and complete setup
git clone https://github.com/fadyFH194/gcal-calendar-api.git
cd gcal-calendar-api
./scripts/complete-setup.sh

# Health check
export BASE=http://localhost:8000
curl -s $BASE/healthz/ | jq
```

#### Manual Setup (If Issues Arise)
```bash
# Clone and start
git clone https://github.com/fadyFH194/gcal-calendar-api.git
cd gcal-calendar-api

# Fix migration issues (if needed)
./scripts/fix-migrations.sh

# Start services
make dc-up
./scripts/docker-setup.sh

# Health check
export BASE=http://localhost:8000
curl -s $BASE/healthz/ | jq
```

**Expected:** `{ "status": "ok" }`

The Docker setup automatically:
- Fixes migration dependency issues
- Builds Docker images
- Starts PostgreSQL database
- Runs migrations
- Creates demo user with token
- Seeds sample events
- Starts the development server

### Option 2: Local Development

```bash
# Set up environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
make install
cp .env.example .env
make migrate
make run


# Health check
export BASE=http://localhost:8000
curl -s $BASE/healthz/ | jq
```

## Manual Testing

for extensive manual testing, follow MAN_TESTING.md 

## API Endpoints
This project is built as App-Based Structure based on the Django documentation (events, gcal, and accounts) for Modularity.

### Core Events (Level 1)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/token/` | Get authentication token |
| GET | `/api/me/` | Get current user profile |
| GET | `/api/events/` | List events (owned only) |
| POST | `/api/events/` | Create new event |
| GET | `/api/events/{id}/` | Get specific event |
| PATCH | `/api/events/{id}/` | Update event |
| DELETE | `/api/events/{id}/` | Delete event |
| GET | `/healthz/` | Health check |

### Invitations (Level 2)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/events/{id}/invite/` | Send invitations |
| GET | `/api/invitations/` | List received invitations |
| POST | `/api/invitations/{id}/respond/` | Respond to invitation |
| GET | `/api/events/{id}/attendees/` | List event attendees |
| GET | `/api/events/my/` | List owned + invited events |

### Recurring Events (Level 3)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/series/` | Create event series |
| GET | `/api/series/{id}/` | Get series details |
| GET | `/api/series/{id}/instances/` | List series instances |
| POST | `/api/series/{id}/exceptions/` | Create exception |
| POST | `/api/series/{id}/split/` | Split series |
| DELETE | `/api/series/{id}/delete/` | Delete series |
| GET | `/api/instances/` | List all my instances |

## Query Parameters

### Time Range Filtering
- `start` - Start time (ISO-8601, timezone-aware)
- `end` - End time (ISO-8601, timezone-aware)

### Calendar Views
- `view` - Calendar view type (`day`, `week`, `month`)
- `date` - Reference date (YYYY-MM-DD)

### Display Options
- `tz` - Timezone for local time display (IANA timezone name)
- `limit` - Pagination limit (default: 50)
- `offset` - Pagination offset

### Invitation Filtering
- `status` - Filter by invitation status (`PENDING`, `ACCEPTED`, `DECLINED`, `MAYBE`)

## Architecture

### UTC Storage
All datetimes are stored in UTC for consistency. Timezone conversions happen at the API edges (serializers/views) based on user preferences.

**End-Exclusive Semantics**: All time ranges use end-exclusive semantics `[start, end)` to avoid fencepost bugs. All-day events span from 00:00:00 local time to 00:00:00 of the next day local time, converted to UTC.

**DST Handling**: The system correctly handles Daylight Saving Time transitions. All-day events on DST change days are normalized to the correct UTC ranges. Timed events crossing DST boundaries are stored with their actual UTC times.

### Recurrence Engine
- **Hybrid Strategy**: On-the-fly computation for general queries with materialized exceptions
- **RFC 5545 Compliance**: Standard weekday tokens (MO, TU, WE, TH, FR, SA, SU)
- **Performance**: Capped at 1000 instances per request to prevent abuse
- **Flexibility**: Support for daily, weekly, monthly, and yearly patterns

### Security
- **Authentication**: Token-based authentication required for all endpoints
- **Authorization**: Users can only access their own events and invited events
- **Input Validation**: Strict timezone and datetime validation
- **Error Handling**: Consistent JSON error responses with no internal details exposed
- **Rate Limiting**: 60 requests/minute (anonymous), 600 requests/minute (authenticated)

### Data Integrity
- **Transactions**: All write operations use database transactions
- **Ownership Checks**: Service layer enforces business rules
- **Idempotency**: Safe re-invitations and response handling
- **Validation**: Comprehensive input validation at all levels

## Development

### Seeding Data

#### Docker
```bash
# Basic seeding
make dc-shell
python manage.py seed_events --email demo@example.com
exit

# With invitations
make dc-shell
python manage.py seed_events --email alice@example.com --invite bob@example.com,carol@example.com
exit
```

#### Local Development
```bash
# Basic seeding
python manage.py seed_events --email demo@example.com

# With invitations
python manage.py seed_events --email alice@example.com --invite bob@example.com,carol@example.com
```

### Docker Commands
```bash
# Development
make dc-up          # Start services
make dc-down        # Stop services
make dc-logs        # View logs
make dc-shell       # Open shell in container
make dc-test        # Run tests in container

# Production
make dc-prod-up     # Start production services
make dc-prod-down   # Stop production services
```

### Local Development Commands
```bash
# Basic commands
make install        # Install dependencies
make migrate        # Run migrations
make run           # Start development server
make test          # Run tests

# Database
python manage.py migrate
python manage.py createsuperuser
python manage.py shell
```

### Database Access

#### Docker
```bash
# Access PostgreSQL directly
docker-compose exec db psql -U gcal -d gcal

# Run Django shell
make dc-shell
python manage.py shell
exit

# Create superuser
make dc-shell
python manage.py createsuperuser
exit
```

#### Local Development
```bash
# SQLite database (default)
python manage.py shell
python manage.py dbshell

# PostgreSQL (if configured)
psql -U gcal -d gcal -h localhost
```

## Production Deployment

### Environment Variables
```bash
# Required
DEBUG=False
SECRET_KEY=your-secure-secret-key
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DATABASE_URL=postgres://user:password@host:port/dbname

# Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS=True
SECURE_HSTS_PRELOAD=True
```

### Docker Production
```bash
# Set up production environment
cp env.prod.example .env.prod
# Edit .env.prod with your production values

# Start production services
make dc-prod-up
```

## Error Responses

All errors follow a consistent JSON format:

```json
{
  "error": {
    "type": "ValidationError",
    "detail": "start_time must be timezone-aware",
    "fields": {
      "start_time": ["This field is required."]
    }
  }
}
```

## Testing
for running test suits
```
python manage.py test -v 2
```


- **151 tests** across all feature levels
- **Model tests**: Constraints, relationships, validation
- **Service tests**: Business logic, transactions, error handling
- **View tests**: API endpoints, authentication, pagination
- **Integration tests**: End-to-end workflows
- **Edge cases**: DST handling, timezone validation, error scenarios
