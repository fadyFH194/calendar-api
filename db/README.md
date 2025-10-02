"""
Database design and optimization notes.

Documents the rationale behind database indexes and constraints
for optimal query performance and data integrity.
"""

# Database Indexes

## Primary Indexes

### idx_event_owner_start
- **Fields**: (owner_id, start_time)
- **Purpose**: Optimizes common "my events by time" queries
- **Usage**: User-scoped event listing and time-based filtering

### idx_event_owner_start_partial (Postgres only)
- **Fields**: (owner_id, start_time) WHERE is_all_day = false
- **Purpose**: Optimizes timed event queries specifically
- **Rationale**: Timed events are queried more frequently than all-day events
- **Benefit**: Smaller index size, faster queries for common use case

## Constraints

### event_end_after_start
- **Type**: Check constraint
- **Condition**: end_time > start_time
- **Purpose**: Ensures data integrity at database level
- **Benefit**: Prevents invalid event data regardless of application logic

## Query Patterns

### Common Queries Optimized

1. **User Events by Time Range**
   ```sql
   SELECT * FROM events_event 
   WHERE owner_id = ? AND start_time >= ? AND start_time < ?
   ORDER BY start_time;
   ```
   - Uses: idx_event_owner_start

2. **Overlapping Events**
   ```sql
   SELECT * FROM events_event 
   WHERE owner_id = ? AND start_time < ? AND end_time > ?
   ORDER BY start_time;
   ```
   - Uses: idx_event_owner_start (partial for timed events)

3. **All-Day Events by Date**
   ```sql
   SELECT * FROM events_event 
   WHERE owner_id = ? AND is_all_day = true AND start_time >= ? AND start_time < ?
   ```
   - Uses: idx_event_owner_start (full index)

## Performance Considerations

- **UTC Storage**: All datetimes stored in UTC for consistency
- **Timezone Conversion**: Handled at application layer
- **Index Selectivity**: Partial index reduces size for common queries
- **Concurrent Creation**: Indexes created with CONCURRENTLY to avoid blocking
