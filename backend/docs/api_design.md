# API Design Principles

This document explains the design decisions for the EventFlow REST API, following industry best practices.

## Interface Stability

### Versioning Strategy
- **Current**: No version prefix (v1 implicit)
- **Future**: Add `/api/v2/...` when breaking changes needed
- **Migration**: Support both v1 and v2 simultaneously during transition

### Backward Compatibility Rules
1. **Never remove fields** from responses (clients may depend on them)
2. **Never change field types** (string → number breaks parsers)
3. **Never make required fields optional** (breaks validation)
4. **New optional fields are safe** (additive changes)
5. **New optional query params are safe** (ignored by old clients)

### Deprecation Process
```
1. Announce deprecation in docs + response headers
2. Add `Deprecated: true` to OpenAPI spec
3. Support deprecated endpoint for 6+ months
4. Add sunset date header: `Sunset: Sat, 31 Dec 2024 23:59:59 GMT`
5. Return 410 Gone after sunset date
```

## Resource Design

### RESTful Principles

#### Events Resource
- **Collection**: `GET /api/events` - List events
- **Item**: `GET /api/events/:id` - Get single event (not implemented yet)
- **Create**: `POST /api/events` - Create new event (admin)
- **Update**: `PUT /api/events/:id` - Replace event (admin)
- **Delete**: `DELETE /api/events/:id` - Soft delete event (admin)
- **Search**: `GET /api/events/search?q=...` - Filtered search

**Why `/search` instead of query params on collection?**
- Explicit search intent (different cache strategy)
- Allows future POST /search with request body for complex queries
- Separates "list all" from "search specific"

#### Bookings Sub-Resource
- **Action**: `POST /api/events/:id/book` - Book event tickets

**Why not `POST /api/bookings`?**
- Booking is conceptually an action on an event, not creating standalone booking
- Route makes relationship explicit: booking belongs to event
- Aligns with user mental model: "book this event"

**Alternative considered:** `POST /api/bookings` with `{"event_id": 123}`
- **Rejected**: Less RESTful, hides event-booking relationship

## Query Parameter Design

### Search Filters
```
GET /api/events/search?q=rock&venue=madison&category=concert&min_price=1000&max_price=5000
```

**Design Decisions:**

1. **All optional, all combinable** (AND logic)
   - Flexible: clients use what they need
   - Additive: new filters don't break existing clients

2. **Case-insensitive partial match for text** (`q`, `venue`)
   - User-friendly: "Madison" matches "madison square garden"
   - SQL: `WHERE name ILIKE '%rock%'`

3. **Exact match for enums** (`category`)
   - Predictable: either matches or doesn't
   - Efficient: indexed equality check

4. **Inclusive ranges** (`min_price`, `max_price`, `start_date`, `end_date`)
   - Intuitive: "between 1000 and 5000" includes endpoints
   - SQL: `WHERE price >= 1000 AND price <= 5000`

5. **Date parameters use ISO 8601 date format** (`YYYY-MM-DD`)
   - Standard: `start_date=2024-12-25`
   - Time agnostic: matches entire day

### Pagination
```
GET /api/events?limit=50&offset=100
```

**Design Decisions:**

1. **Offset-based pagination** (not cursor-based)
   - **Pro**: Simple to implement, easy to understand
   - **Pro**: Jump to arbitrary page (page 5 = offset=200, limit=50)
   - **Con**: Inconsistent results if data changes during pagination
   - **Con**: Inefficient for large offsets (database scans all rows)
   
2. **Why not cursor-based?** (e.g., `?cursor=abc123`)
   - **Trade-off**: More complex to implement
   - **Future**: Can add `?cursor=...` alongside `?offset=...`
   - **When needed**: Very large datasets (1M+ events)

3. **Default limit: 50, max limit: 100**
   - Prevents excessive data transfer
   - Clients that need more must paginate

4. **No total count returned** (intentional)
   - **Why**: `COUNT(*)` is expensive on large tables
   - **Alternative**: Return `has_more: true/false` in response
   - **Future**: Add `?include_total=true` opt-in parameter

### Error on Invalid Ranges
```
GET /api/events/search?min_price=10000&max_price=5000
→ 422 Unprocessable Entity
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "min_price cannot be greater than max_price"
  }
}
```

**Why 422, not 400?**
- **422**: Semantic error (parameters valid format, invalid combination)
- **400**: Syntax error (malformed parameters)

## HTTP Status Codes

### Success Codes
- **200 OK**: Successful GET, PUT
- **201 Created**: Successful POST with new resource
- **204 No Content**: Successful DELETE

### Client Error Codes
- **400 Bad Request**: Malformed request (invalid JSON, missing required body)
- **401 Unauthorized**: Authentication required (missing/invalid token)
- **403 Forbidden**: Authenticated but not authorized (user trying admin action)
- **404 Not Found**: Resource doesn't exist (or soft-deleted)
- **409 Conflict**: Business rule violation (duplicate event_code, insufficient seats)
- **422 Unprocessable Entity**: Validation error (weak password, negative price)

### Server Error Codes
- **500 Internal Server Error**: Unexpected errors (caught by exception handler)

## Error Response Format

### Consistent Structure
```json
{
  "error": {
    "code": "MACHINE_READABLE_CODE",
    "message": "Human-readable error description",
    "details": {...}  // Optional, for validation errors
  }
}
```

**Design Principles:**

1. **Machine-readable `code`** for client logic
   ```javascript
   if (error.code === 'INSUFFICIENT_SEATS') {
     showSoldOutMessage();
   }
   ```

2. **Human-readable `message`** for displaying to users
   - Never show raw SQL errors
   - Never expose internal paths/stack traces

3. **Validation errors include field details**
   ```json
   {
     "error": {
       "code": "VALIDATION_ERROR",
       "message": "password: Password must contain at least one uppercase letter",
       "details": [...]
     }
   }
   ```

## Security Considerations

### No User Enumeration
```
POST /api/auth/login
{
  "email": "nonexistent@example.com",
  "password": "wrong"
}
→ 401 {"error": {"code": "INVALID_CREDENTIALS", "message": "Invalid email or password"}}

POST /api/auth/login
{
  "email": "exists@example.com",
  "password": "wrong"
}
→ 401 {"error": {"code": "INVALID_CREDENTIALS", "message": "Invalid email or password"}}
```

**Same error for both** prevents attackers from discovering valid emails.

### Rate Limiting (Future)
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1703980800
```

**Strategy:**
- 100 requests/minute per IP for public endpoints
- 1000 requests/minute for authenticated users
- Stricter limits on expensive operations (search: 20/min)

### CORS (Production)
```python
# Allow specific origins only
origins = [
    "https://eventflow.com",
    "https://www.eventflow.com"
]
```

**Never use `origins = ["*"]` in production** (allows credential theft).

## Idempotency

### POST /api/events/:id/book is NOT idempotent
- Submitting twice creates two bookings
- **Future solution**: Accept `Idempotency-Key` header
  ```
  POST /api/events/123/book
  Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000
  ```
- Server stores key + response, deduplicates retries

### PUT /api/events/:id IS idempotent
- Submitting same data multiple times has same effect
- Safe to retry on network failure

### DELETE /api/events/:id IS idempotent
- First delete: 204 (success)
- Second delete: 404 (already deleted)
- Final state is the same: event deleted

## Atomic Operations

### Booking Prevents Overselling
```sql
-- Atomic UPDATE with WHERE condition
UPDATE events 
SET seats_available = seats_available - 3
WHERE id = 123 
  AND deleted_at IS NULL 
  AND seats_available >= 3
RETURNING *;
```

**How it works:**
1. Database acquires row lock
2. Checks `seats_available >= 3`
3. If true: decrement and return updated row
4. If false: return NULL (booking fails)
5. Lock released

**Concurrency scenario:**
- 5 seats available
- 10 concurrent requests for 1 seat each
- **Result**: Exactly 5 succeed (database serializes updates)

### Why not SELECT then UPDATE?
```python
# ❌ WRONG: Race condition
event = await db.get(event_id)
if event.seats_available >= tickets:  # Check
    event.seats_available -= tickets  # Update (gap!)
    await db.commit()
```

**Problem**: Two requests can pass the check before either updates.

**Solution**: Use conditional UPDATE in single statement.

## Future API Extensions

### Hypermedia (HATEOAS)
```json
{
  "id": 123,
  "name": "Event",
  "_links": {
    "self": {"href": "/api/events/123"},
    "book": {"href": "/api/events/123/book", "method": "POST"},
    "update": {"href": "/api/events/123", "method": "PUT"}
  }
}
```

**Benefits:** Clients discover actions from response, less hardcoding.

### GraphQL Alternative
- Single endpoint: `POST /graphql`
- Clients request exactly what they need
- **Trade-off**: More complex, harder to cache

### Webhooks
- `POST /api/webhooks` - Subscribe to events
- Notify external systems when bookings occur
- Payload: `{"event": "booking.created", "data": {...}}`

## References

- [REST API Best Practices](https://restfulapi.net/)
- [HTTP Status Code Decision Diagram](https://github.com/for-GET/know-your-http-well)
- [Google API Design Guide](https://cloud.google.com/apis/design)
- [Zalando RESTful API Guidelines](https://opensource.zalando.com/restful-api-guidelines/)
