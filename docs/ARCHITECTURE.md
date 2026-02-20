# Architecture

## Overview

PulseAPI follows a layered clean architecture pattern. Each layer has a single responsibility and communicates only with the layer directly below it.

## Layers

### 1. API Layer (`app/api/v1/routes/`)
- Handles HTTP request/response concerns
- Input validation via Pydantic schemas
- Route definitions with FastAPI decorators
- Dependency injection for auth, rate limiting, DB sessions
- Does NOT contain business logic

### 2. Service Layer (`app/services/`)
- Contains all business logic
- Orchestrates repository calls
- Handles caching (get/set/invalidate)
- Records audit log entries
- Raises domain exceptions (NotFoundError, ConflictError, etc.)

### 3. Repository Layer (`app/repositories/`)
- Data access abstraction over SQLAlchemy
- Generic `BaseRepository` with CRUD operations
- Specialized repositories for entity-specific queries
- Handles soft delete filtering

### 4. Model Layer (`app/models/`)
- SQLAlchemy ORM models
- Table definitions, indexes, relationships
- Mixins for common patterns (timestamps, soft delete, UUID PKs)

### 5. Schema Layer (`app/schemas/`)
- Pydantic v2 models for API contracts
- Separate Create/Update/Response schemas per entity
- Pagination and error response schemas

## Request Flow

```
Client Request
    → Middleware (RequestID, Metrics, CORS)
    → Route Handler (validates input, extracts auth)
    → Service (business logic, caching, audit)
    → Repository (DB query via SQLAlchemy)
    → Database (PostgreSQL)
    → Response serialized via Pydantic schema
```

## Cross-Cutting Concerns

### Authentication
- JWT tokens validated in `get_current_user` dependency
- Tokens carry user ID and role in claims
- Admin routes use `require_admin` dependency

### Caching
- Redis-backed with key pattern `{entity}:list:{params}`
- Short TTL (30s) for list endpoints
- Invalidated on any mutation (create/update/delete)

### Rate Limiting
- Fixed-window counter in Redis
- General: 60 req/min per IP
- Auth endpoints: 10 req/min per IP
- Fails open if Redis is unavailable

### Logging
- Structured JSON format
- Request correlation ID attached to all log entries
- Separate from access logs

### Error Handling
- `AppException` base class with error_code
- Centralized exception handlers in `main.py`
- Unhandled exceptions return generic 500 (no stack trace leak)
