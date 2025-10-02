# Manual Testing Guide (L1 + L2 + L3)

This document provides comprehensive manual testing procedures for all three levels of the calendar application. This is append-only documentation and doesn't alter any existing code.

## Conventions & Prerequisites

**Shell conventions:**
- Use bash with `set -euo pipefail`
- Requires `jq` and `python`/`venv`
- All commands are copy-pasteable

**Environment variables used throughout:**
- `BASE=http://localhost:8000`
- `TOKEN`, `ALICE_TOKEN`, `BOB_TOKEN`, `CAROL_TOKEN` (40-character hex tokens)
- `EVENT_ID`, `SERIES_ID`, `INV_ID` (UUIDs)

**Important notes:**
- End-exclusive `[start, end)` semantics throughout
- All datetimes must be timezone-aware (UTC at rest)
- Never paste tokens into version control; redact in screenshots

## Global Setup (applies to all levels)

### Local Development

From repo root:

```bash
python -m venv .venv && source .venv/bin/activate
make install
cp .env.example .env
make migrate #make sure database is switched to sqlite for local testing
make run  # or: python manage.py runserver
```

**Health check:**
```bash
export BASE=http://localhost:8000
curl -s $BASE/healthz/ | jq
```

**Expected:** `{ "status": "ok" }`

## Level 1 — Events (Owned-Only)

**If using local development:**
```bash
# Create demo user & token
python manage.py create_demo_user --email demo@example.com --password demo123 --timezone America/Los_Angeles
python manage.py drf_create_token demo@example.com
export TOKEN=PASTE_YOUR_TOKEN_HERE
```

### 1.1 Authentication Guard
```bash
# Verify auth guard 
curl -s -o /dev/null -w "%{http_code}\n" $BASE/api/me
```


### 1.2 User Profile
```bash
# Get user profile (with token)
curl -s -H "Authorization: Token $TOKEN" $BASE/api/me/ | jq
```

**Expected:** User object with `id`, `email`, `first_name`, `last_name`, `name`, `timezone`

### 1.3 Create Events

**All-day event:**
```bash
curl -s -X POST "$BASE/api/events/" \
  -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"All Day 🤝","is_all_day":true,"date":"2025-01-15"}' | jq
```

**Expected:** `is_all_day: true`, UTC `start_time`/`end_time` reflect end-exclusive normalization (e.g., `2025-01-15T08:00:00Z` to `2025-01-16T08:00:00Z` for LA timezone)

**Timed event:**
```bash
START=$(python - <<'PY'
from datetime import datetime, timezone, timedelta
print((datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
PY
)
END=$(python - <<'PY'
from datetime import datetime, timezone, timedelta
print((datetime.now(timezone.utc)+timedelta(hours=2)).isoformat())
PY
)
curl -s -X POST "$BASE/api/events/" \
  -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d "{\"title\":\"1:1 Sync\",\"start_time\":\"$START\",\"end_time\":\"$END\"}" | jq
```

**Expected:** Event object with `is_all_day: false`, proper UTC times, and `*_local` fields

### 1.4 List Events

**By range:**
```bash
curl -s -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?start=2025-09-30T20:00:00Z&end=2025-09-30T22:00:00Z&tz=America/Los_Angeles" | jq
```

**Expected:** Paginated results with `count`, `next`, `previous`, `results` array containing events with `*_local` fields

**Calendar views:**
```bash
# Day view
curl -s -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?view=day&date=2025-01-15&tz=America/Los_Angeles" | jq

# Week view
curl -s -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?view=week&date=2025-01-13&tz=America/Los_Angeles" | jq

# Month view
curl -s -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?view=month&date=2025-01-01&tz=America/Los_Angeles" | jq
```

**Expected:** Each returns paginated results with events in the specified time window

### 1.5 Update & Delete
```bash
# Get event ID
export EID=$(curl -s -H "Authorization: Token $TOKEN" "$BASE/api/events/" | jq -r '.results[0].id')

# Update title
curl -s -X PATCH "$BASE/api/events/$EID/" \
  -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"1:1 Sync (updated)"}' | jq

# Delete event
curl -s -X DELETE "$BASE/api/events/$EID/" -H "Authorization: Token $TOKEN" -i
```

**Expected:** PATCH returns updated event; DELETE returns `204 No Content`

### 1.6 Pagination
```bash
# Create 70 events quickly
for i in $(seq 1 70); do
  S=$(python - <<'PY'
from datetime import datetime, timezone, timedelta
print((datetime.now(timezone.utc)+timedelta(days=1,hours=1)).isoformat())
PY
)
  E=$(python - <<'PY'
from datetime import datetime, timezone, timedelta
print((datetime.now(timezone.utc)+timedelta(days=1,hours=2)).isoformat())
PY
)
  curl -s -X POST "$BASE/api/events/" \
    -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
    -d "{\"title\":\"Batch $i\",\"start_time\":\"$S\",\"end_time\":\"$E\"}" >/dev/null
done

# Check pagination
curl -s -H "Authorization: Token $TOKEN" "$BASE/api/events/" | jq '.count,.next,.previous, (.results|length)'

# Fetch next page
NEXT=$(curl -s -H "Authorization: Token $TOKEN" "$BASE/api/events/" | jq -r .next)
curl -s -H "Authorization: Token $TOKEN" "$NEXT" | jq '.results|length'
```

**Expected:** First page shows 50 results, `count` shows total, `next`/`previous` URLs present

### 1.7 Error Cases

**Naive datetime (400):**
```bash
curl -s -o - -w "\n%{http_code}\n" -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?start=2025-01-01T00:00:00&end=2025-01-02T00:00:00" | jq
```

**Expected:** `400` with error about timezone-aware datetimes

**Invalid timezone (500):**
```bash
curl -s -o - -w "\n%{http_code}\n" -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?view=day&date=2025-01-01&tz=PST" | jq
```

**Expected:** `500` with internal server error

**Missing end param (400):**
```bash
curl -s -o - -w "\n%{http_code}\n" -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?start=2025-01-01T00:00:00Z" | jq
```

**Expected:** `400` with error about required parameters

**start >= end (400):**
```bash
curl -s -o - -w "\n%{http_code}\n" -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?start=2025-01-02T00:00:00Z&end=2025-01-01T00:00:00Z" | jq
```

**Expected:** `400` with error about start/end order

**Unauthorized (401):**
```bash
curl -s -o - -w "\n%{http_code}\n" "$BASE/api/events/"
```

**Expected:** `401` with authentication error

### 1.8 DST Manual Checks

**Spring forward (March 9, 2025):**
```bash
# All-day on DST start day
curl -s -X POST "$BASE/api/events/" -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"DST Start","is_all_day":true,"date":"2025-03-09"}' | jq

# List that day
curl -s -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?view=day&date=2025-03-09&tz=America/Los_Angeles" | jq
```

**Expected:** UTC window matches `[00:00 local, next day 00:00 local)` in UTC

**Fall back (November 2, 2025):**
```bash
curl -s -X POST "$BASE/api/events/" -H "Authorization: Token $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"DST End","is_all_day":true,"date":"2025-11-02"}' | jq

curl -s -H "Authorization: Token $TOKEN" \
  "$BASE/api/events/?view=day&date=2025-11-02&tz=America/Los_Angeles" | jq
```

### 1.9 Seed Data
```bash
python manage.py seed_events --email demo@example.com
curl -s -H "Authorization: Token $TOKEN" "$BASE/api/events/?view=week&date=2025-01-01&tz=America/Los_Angeles" | jq
```

**Expected:** Summary table showing seeded events across multiple days

### 1.10 User Isolation
```bash
# Create second user
python manage.py create_demo_user --email other@example.com --password other123 --timezone America/New_York
python manage.py drf_create_token other@example.com
export TOKEN2=$(python manage.py drf_create_token other@example.com | grep -o '[a-f0-9]\{40\}')

# Second user should not see demo's events
curl -s -H "Authorization: Token $TOKEN2" "$BASE/api/events/" | jq '.count'
```

**Expected:** `0` (unless events created for second user)

## Level 2 — Invitations (Owned ∪ Invited Events via /api/events/my/)

**If using local development:**
```bash
# Create 3 users with different timezones
python manage.py create_demo_user --email alice@example.com --password alice123 --timezone America/Los_Angeles
python manage.py create_demo_user --email bob@example.com --password bob123 --timezone America/New_York
python manage.py create_demo_user --email carol@example.com --password carol123 --timezone Europe/London

# Get tokens
ALICE_TOKEN=$(python manage.py drf_create_token alice@example.com | grep -o '[a-f0-9]\{40\}')
BOB_TOKEN=$(python manage.py drf_create_token bob@example.com | grep -o '[a-f0-9]\{40\}')
CAROL_TOKEN=$(python manage.py drf_create_token carol@example.com | grep -o '[a-f0-9]\{40\}')

echo "ALICE_TOKEN=$ALICE_TOKEN"
echo "BOB_TOKEN=$BOB_TOKEN"
echo "CAROL_TOKEN=$CAROL_TOKEN"
```

### 2.1 Create Event (L1 endpoint)
```bash
START=$(python - <<'PY'
from datetime import datetime, timezone, timedelta
print((datetime.now(timezone.utc)+timedelta(hours=2)).isoformat())
PY
)
END=$(python - <<'PY'
from datetime import datetime, timezone, timedelta
print((datetime.now(timezone.utc)+timedelta(hours=3)).isoformat())
PY
)

EVENT_JSON=$(curl -s -X POST "$BASE/api/events/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d "{\"title\":\"L2 Planning\",\"start_time\":\"$START\",\"end_time\":\"$END\"}")
echo "$EVENT_JSON" | jq
EVENT_ID=$(echo "$EVENT_JSON" | jq -r .id)
echo "EVENT_ID=$EVENT_ID"
```

**Expected:** Event created successfully with proper UTC times

### 2.2 Send Invitations

**Invite by emails:**
```bash
curl -s -X POST "$BASE/api/events/$EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"invitee_emails":["bob@example.com","carol@example.com"]}' | jq
```

**Expected:** `{"created":2,"updated":0,"skipped":{"self":0,"duplicate":0,"already_accepted":0}}`

**Re-invite (duplicates skipped):**
```bash
curl -s -X POST "$BASE/api/events/$EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"invitee_emails":["bob@example.com"]}' | jq
```

**Expected:** `skipped.duplicate` increments

**Self-invite blocked:**
```bash
curl -s -X POST "$BASE/api/events/$EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"invitee_emails":["alice@example.com"]}' | jq
```

**Expected:** Summary shows `skipped.self: 1` or clear 400 error

### 2.3 List Invitations
```bash
# Bob sees his pending invites
curl -s -H "Authorization: Token $BOB_TOKEN" "$BASE/api/invitations/?status=PENDING" | jq

# Carol too
curl -s -H "Authorization: Token $CAROL_TOKEN" "$BASE/api/invitations/?status=PENDING" | jq

# Get invitation ID for Bob
BOB_INV_ID=$(curl -s -H "Authorization: Token $BOB_TOKEN" "$BASE/api/invitations/?status=PENDING" | jq -r '.[0].id')
echo "BOB_INV_ID=$BOB_INV_ID"
```

### 2.4 Respond to Invitations

**Accept invitation:**
```bash
curl -s -X POST "$BASE/api/invitations/$BOB_INV_ID/respond/" \
  -H "Authorization: Token $BOB_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"ACCEPTED"}' | jq
```

**Expected:** Updated invitation with `status: "ACCEPTED"` and `responded_at` timestamp

**Idempotent same response:**
```bash
curl -s -X POST "$BASE/api/invitations/$BOB_INV_ID/respond/" \
  -H "Authorization: Token $BOB_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"ACCEPTED"}' | jq
```

**Expected:** Unchanged record; still `ACCEPTED`

**Non-invitee cannot respond:**
```bash
curl -s -o - -w "\n%{http_code}\n" -X POST "$BASE/api/invitations/$BOB_INV_ID/respond/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"DECLINED"}'
```

**Expected:** `404` with standard error JSON

### 2.5 Attendees List

**As owner:**
```bash
curl -s -H "Authorization: Token $ALICE_TOKEN" "$BASE/api/events/$EVENT_ID/attendees/" | jq
```

**As attendee:**
```bash
curl -s -H "Authorization: Token $BOB_TOKEN" "$BASE/api/events/$EVENT_ID/attendees/" | jq
```

**As non-member:**
```bash
python manage.py create_demo_user --email dave@example.com --password dave123 --timezone UTC
DAVE_TOKEN=$(python manage.py drf_create_token dave@example.com | grep -o '[a-f0-9]\{40\}')
curl -s -o - -w "\n%{http_code}\n" -H "Authorization: Token $DAVE_TOKEN" "$BASE/api/events/$EVENT_ID/attendees/"
```

**Expected:** Owner and attendee see attendees list; non-member gets `403`

### 2.6 "My Events" (owned ∪ invited)

**Bob sees invited events:**
```bash
curl -s -H "Authorization: Token $BOB_TOKEN" \
  "$BASE/api/events/my/?view=week&date=2025-01-01&tz=America/New_York" | jq
```

**Bob's owned-only list:**
```bash
curl -s -H "Authorization: Token $BOB_TOKEN" "$BASE/api/events/" | jq '.count'
```

**Expected:** `/api/events/my/` shows invited events; `/api/events/` shows only owned events

### 2.7 Re-invite After Decline
```bash
# Carol declines
CAROL_INV_ID=$(curl -s -H "Authorization: Token $CAROL_TOKEN" "$BASE/api/invitations/?status=PENDING" | jq -r '.[0].id')
curl -s -X POST "$BASE/api/invitations/$CAROL_INV_ID/respond/" \
  -H "Authorization: Token $CAROL_TOKEN" -H "Content-Type: application/json" \
  -d '{"status":"DECLINED"}' | jq

# Alice re-invites Carol
curl -s -X POST "$BASE/api/events/$EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"invitee_emails":["carol@example.com"]}' | jq

# Carol now sees PENDING again
curl -s -H "Authorization: Token $CAROL_TOKEN" "$BASE/api/invitations/?status=PENDING" | jq
```

**Expected:** Carol's invitation resets to `PENDING` status

### 2.8 Error Cases

**Missing body fields:**
```bash
curl -s -o - -w "\n%{http_code}\n" -X POST "$BASE/api/events/$EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{}' | jq
```

**Both ids and emails provided:**
```bash
curl -s -o - -w "\n%{http_code}\n" -X POST "$BASE/api/events/$EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" \
  -d '{"invitee_emails":["bob@example.com"],"invitee_ids":["00000000-0000-0000-0000-000000000000"]}' | jq
```

**Expected:** `400` with global error shape:
```json
{
  "error": {
    "type": "...",
    "detail": "...",
    "fields": { "...": ["..."] }
  }
}
```

### 2.9 Seed with Invites
```bash
python manage.py seed_events --email alice@example.com --invite bob@example.com,carol@example.com

# Bob lists pending invites after seed
curl -s -H "Authorization: Token $BOB_TOKEN" "$BASE/api/invitations/?status=PENDING" | jq
```

**Expected:** Seed command shows per-event invitation summaries; Bob sees new pending invitations

## Level 3 — Recurrence

**If using local development:**
```bash
# Use existing users from L2
export ALICE_TOKEN=e83c42d96da9b42de92c435ab033ee04b5e4da4f
export BOB_TOKEN=3b4dff3b39df4d9057b4af9a0099add2ba851b9f
```

### 3.1 Create Daily Series
```bash
CREATE_SERIES_JSON='{
  "master_event": {
    "title": "Standup",
    "description": "Daily team standup",
    "start_time": "2025-01-01T17:00:00Z",
    "end_time":   "2025-01-01T17:15:00Z",
    "is_all_day": false
  },
  "rule": {
    "freq": "DAILY",
    "interval": 1,
    "count": 10
  }
}'

RESP=$(curl -s -X POST "$BASE/api/series/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d "$CREATE_SERIES_JSON")

echo "$RESP" | jq
export SERIES_ID=$(echo "$RESP" | python -c 'import sys, json; print(json.load(sys.stdin)["id"])')
echo "SERIES_ID=$SERIES_ID"
```

**Expected:** `201` with series payload including master event and rule details

### 3.2 List Series Instances
```bash
curl -s "$BASE/api/series/$SERIES_ID/instances/?start=2025-01-01T00:00:00Z&end=2025-01-08T00:00:00Z&tz=America/Los_Angeles" \
  -H "Authorization: Token $ALICE_TOKEN" | jq
```

**Expected:** 7 instances at 17:00Z daily (Jan 1-7), paginated response with `count`, `next`, `previous`, `results`

### 3.3 Weekly Series with byweekday
```bash
CREATE_WEEKLY='{
  "master_event": {
    "title": "MWF Sync",
    "start_time": "2025-01-01T17:30:00Z",
    "end_time":   "2025-01-01T18:00:00Z"
  },
  "rule": {
    "freq": "WEEKLY",
    "interval": 1,
    "byweekday": ["MO","WE","FR"],
    "until": "2025-01-31T00:00:00Z",
    "wkst": 1
  }
}'

# Create the series
RESP2=$(curl -s -H "Authorization: Token $ALICE_TOKEN" -H "Content-Type: application/json" -X POST "$BASE/api/series/" -d '{"master_event": {"title": "Weekly Team Meeting", "description": "Our regular team sync", "start_time": "2025-01-06T14:00:00Z", "end_time": "2025-01-06T15:00:00Z", "is_all_day": false}, "rule": {"freq": "WEEKLY", "interval": 1, "byweekday": "MO", "count": 10}}')

# Extract the series ID
export SERIES_WEEKLY_ID=$(echo "$RESP2" | jq -r '.id')

# Verify the ID was extracted correctly
echo "Series ID: $SERIES_WEEKLY_ID"

# Query instances
curl -s "$BASE/api/series/$SERIES_WEEKLY_ID/instances/?start=2025-01-01T00:00:00Z&end=2025-01-15T00:00:00Z&tz=America/Los_Angeles" \
  -H "Authorization: Token $ALICE_TOKEN" | jq
```

**Expected:** Only Mon/Wed/Fri instances appear; end-exclusive window respected

### 3.4 Exceptions

**MODIFY a single occurrence:**
```bash
MODIFY_JSON='{
  "type": "MODIFY",
  "occurrence_start": "2025-01-03T17:00:00Z",
  "title": "Standup (moved to 18:00Z)",
  "start_time": "2025-01-03T18:00:00Z",
  "end_time":   "2025-01-03T18:15:00Z"
}'

curl -s -X POST "$BASE/api/series/$SERIES_ID/exceptions/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d "$MODIFY_JSON" | jq
```

**Expected:** `200` with `{status:"ok", ...}` payload

**CANCEL a single occurrence:**
```bash
CANCEL_JSON='{
  "type": "CANCEL",
  "occurrence_start": "2025-01-04T17:00:00Z"
}'

curl -s -X POST "$BASE/api/series/$SERIES_ID/exceptions/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d "$CANCEL_JSON" | jq

# Re-list instances to confirm Jan 4 is missing
curl -s "$BASE/api/series/$SERIES_ID/instances/?start=2025-01-01T00:00:00Z&end=2025-01-08T00:00:00Z" \
  -H "Authorization: Token $ALICE_TOKEN" | jq
```

**Expected:** Jan 3 shows modified time/title with `source: "EXCEPTION"`; Jan 4 is missing

### 3.5 "This and Future" Split
```bash
SPLIT_JSON='{
  "occurrence_start": "2025-01-05T17:00:00Z"
}'

curl -s -X POST "$BASE/api/series/$SERIES_ID/split/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d "$SPLIT_JSON" | jq
```

**Expected:** `200` with `{ old_series_id, new_series_id }`

**Verify split results:**
```bash
# Old series (should end before split)
curl -s "$BASE/api/series/$SERIES_ID/instances/?start=2025-01-01T00:00:00Z&end=2025-01-08T00:00:00Z" \
  -H "Authorization: Token $ALICE_TOKEN" | jq '.count'

# New series (should start at split)
export NEW_SERIES_ID=$(curl -s -X POST "$BASE/api/series/$SERIES_ID/split/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d "$SPLIT_JSON" | jq -r '.new_series_id')

curl -s "$BASE/api/series/$NEW_SERIES_ID/instances/?start=2025-01-01T00:00:00Z&end=2025-01-08T00:00:00Z" \
  -H "Authorization: Token $ALICE_TOKEN" | jq '.count'
```

**Expected:** Old series no longer yields instances at/after split; new series begins at split boundary

### 3.6 "All My Instances" (owned ∪ invited)

**Invite Bob to weekly master event:**
```bash
# Get master event ID
SERIES_DETAIL=$(curl -s "$BASE/api/series/$SERIES_WEEKLY_ID/" -H "Authorization: Token $ALICE_TOKEN")
export WEEKLY_MASTER_EVENT_ID=$(echo "$SERIES_DETAIL" | python -c 'import sys, json; print(json.load(sys.stdin)["master_event"]["id"])')

# Send invite (L2 endpoint)
curl -s -X POST "$BASE/api/events/$WEEKLY_MASTER_EVENT_ID/invite/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"invitee_emails": ["bob@example.com"]}' | jq

# Bob accepts (L2 endpoint)
INVITES=$(curl -s "$BASE/api/invitations/" -H "Authorization: Token $BOB_TOKEN")
INV_ID=$(curl -s "$BASE/api/invitations/" -H "Authorization: Token $BOB_TOKEN" | jq -r '.[0].id')
curl -s -X POST "$BASE/api/invitations/$INV_ID/respond/" \
  -H "Authorization: Token $BOB_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"status": "ACCEPTED"}' | jq
```

**Bob lists all instances:**
```bash
curl -s "$BASE/api/instances/?start=2025-01-01T00:00:00Z&end=2025-01-31T00:00:00Z&tz=America/New_York" \
  -H "Authorization: Token $BOB_TOKEN" | jq
```

**Expected:** Bob sees instances from series he's invited to, even without owning them

### 3.7 Security Checks

**Bob cannot view Alice's series:**
```bash
curl -s "$BASE/api/series/$SERIES_ID/" -H "Authorization: Token $BOB_TOKEN" | jq
```

**Bob cannot create exceptions:**
```bash
curl -s -X POST "$BASE/api/series/$SERIES_ID/exceptions/" \
  -H "Authorization: Token $BOB_TOKEN" -H "Content-Type: application/json" \
  -d '{"type":"CANCEL","occurrence_start":"2025-01-06T17:00:00Z"}' | jq
```

**Bob cannot delete series:**
```bash
curl -s -X DELETE "$BASE/api/series/$SERIES_ID/delete/" \
  -H "Authorization: Token $BOB_TOKEN" | jq
```

**Expected:** All return `403` with `NotOwnerError` and consistent error JSON

### 3.8 Validation Checks

**Missing start or end:**
```bash
curl -s -o - -w "\n%{http_code}\n" "$BASE/api/series/$SERIES_ID/instances/?start=2025-01-01T00:00:00Z" \
  -H "Authorization: Token $ALICE_TOKEN" | jq
```

**Naive datetimes:**
```bash
curl -s -o - -w "\n%{http_code}\n" "$BASE/api/series/$SERIES_ID/instances/?start=2025-01-01T00:00:00&end=2025-01-02T00:00:00" \
  -H "Authorization: Token $ALICE_TOKEN" | jq
```

**Invalid byweekday:**
```bash
curl -s -X POST "$BASE/api/series/" \
  -H "Authorization: Token $ALICE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"master_event":{"title":"Test","start_time":"2025-01-01T10:00:00Z","end_time":"2025-01-01T11:00:00Z"},"rule":{"freq":"WEEKLY","byweekday":["INVALID"]}}' | jq
```

**Expected:** All return `400` with global error shape

### 3.9 Pagination
```bash
curl -s "$BASE/api/series/$SERIES_ID/instances/?start=2025-01-01T00:00:00Z&end=2025-01-31T00:00:00Z&limit=2" \
  -H "Authorization: Token $ALICE_TOKEN" | jq
```

**Expected:** `count`, `next`, `previous` behave correctly with `limit=2`

## Troubleshooting & Tips

### Common Issues

**401s:** Confirm `Authorization: Token <token>` header and token matches correct user

**400 on range:** Ensure start/end are ISO-8601 with timezone (e.g., `Z` or `+00:00`)

**Empty results:** Double-check date + tz combination; remember ranges are end-exclusive `[start, end)`

### Token Management

- Tokens are 40-character hex strings
- Use `python manage.py drf_create_token <email>` to generate
- Store in environment variables, never commit to version control
- Each user needs separate token for multi-user testing

### Timezone Handling

- All datetimes stored as UTC in database
- `tz` parameter adds `*_local` fields to responses
- Use proper IANA timezone names (e.g., `America/Los_Angeles`, not `PST`)
- DST transitions handled automatically by `zoneinfo`

## Cleanup

### Delete Events/Series
```bash
# Delete specific event
curl -i -X DELETE "$BASE/api/events/$EVENT_ID/" -H "Authorization: Token $ALICE_TOKEN"

# Delete series
curl -s -X DELETE "$BASE/api/series/$SERIES_ID/delete/" \
  -H "Authorization: Token $ALICE_TOKEN" -i
```

### Verify No Regressions
```bash
# L1 endpoints still work
curl -s "$BASE/api/events/" -H "Authorization: Token $ALICE_TOKEN" | jq

# L2 endpoints still work
curl -s "$BASE/api/events/my/?view=week&date=2025-01-05" -H "Authorization: Token $BOB_TOKEN" | jq
```

**Expected:** All L1/L2 endpoints behave as originally designed
