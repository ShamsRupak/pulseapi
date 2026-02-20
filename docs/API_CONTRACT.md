# API Contract

Base URL: `http://localhost:8000`
API Prefix: `/api/v1`

## Authentication

All endpoints except `/auth/register`, `/auth/login`, `/auth/logout`, `/health`, and `/metrics` require a Bearer token in the `Authorization` header.

```
Authorization: Bearer <access_token>
```

## Common Response Codes

| Code | Meaning                          |
|------|----------------------------------|
| 200  | Success                          |
| 201  | Created                          |
| 400  | Bad request / validation error   |
| 401  | Unauthorized (invalid/expired token) |
| 403  | Forbidden (insufficient role)    |
| 404  | Resource not found               |
| 409  | Conflict (duplicate resource)    |
| 422  | Validation error (Pydantic)      |
| 429  | Rate limit exceeded              |
| 500  | Internal server error            |

## Error Response Format

```json
{
  "error_code": "NOT_FOUND",
  "detail": "Project with id '...' not found",
  "request_id": "uuid-v4"
}
```

## Pagination

All list endpoints support pagination:

| Parameter   | Default | Range    |
|-------------|---------|----------|
| `page`      | 1       | >= 1     |
| `page_size` | 20      | 1 - 100  |

Response format:
```json
{
  "items": [...],
  "total": 42,
  "page": 1,
  "page_size": 20,
  "total_pages": 3
}
```

## Endpoints

### POST /api/v1/auth/register
Create a new user account.
- Body: `{ "email": "...", "password": "...", "full_name": "..." }`
- Response: `201` with user object
- Errors: `409` (duplicate email), `422` (validation)

### POST /api/v1/auth/login
Authenticate and receive tokens.
- Body: `{ "email": "...", "password": "..." }`
- Response: `200` with `{ "access_token", "refresh_token", "token_type" }`
- Errors: `401` (bad credentials)

### POST /api/v1/auth/refresh
Get new tokens using a refresh token.
- Body: `{ "refresh_token": "..." }`
- Response: `200` with new token pair
- Errors: `401` (invalid/expired refresh token)

### POST /api/v1/auth/logout
Client-side logout.
- Response: `200` with message

### GET /api/v1/auth/me
Get current authenticated user.
- Response: `200` with user object
- Errors: `401`

### GET /api/v1/projects
List projects with optional search.
- Query: `page`, `page_size`, `search`
- Response: `200` with paginated projects

### POST /api/v1/projects
Create a project.
- Body: `{ "name", "slug", "description?" }`
- Response: `201` with project object
- Errors: `409` (duplicate slug)

### GET /api/v1/projects/{id}
Get project by ID.
- Response: `200` or `404`

### PATCH /api/v1/projects/{id}
Update a project.
- Body: `{ "name?", "description?" }`
- Response: `200` with updated project

### DELETE /api/v1/projects/{id}
Soft delete a project.
- Response: `200` with message

### GET /api/v1/tasks
List tasks with filtering.
- Query: `page`, `page_size`, `project_id`, `status`, `assignee_id`
- Response: `200` with paginated tasks

### POST /api/v1/tasks
Create a task.
- Body: `{ "title", "project_id", "description?", "priority?", "assignee_id?" }`
- Response: `201` with task object

### GET /api/v1/tasks/{id}
Get task by ID.
- Response: `200` or `404`

### PATCH /api/v1/tasks/{id}
Update a task (status, priority, assignee, etc.).
- Body: `{ "title?", "description?", "status?", "priority?", "assignee_id?" }`
- Response: `200` with updated task

### DELETE /api/v1/tasks/{id}
Soft delete a task.
- Response: `200` with message

### GET /api/v1/tasks/{id}/comments
List comments on a task.
- Response: `200` with paginated comments

### POST /api/v1/tasks/{id}/comments
Add a comment to a task.
- Body: `{ "body" }`
- Response: `201` with comment object

### GET /api/v1/incidents
List incidents with filtering.
- Query: `page`, `page_size`, `project_id`, `severity`, `status`
- Response: `200` with paginated incidents

### POST /api/v1/incidents
Report a new incident.
- Body: `{ "title", "project_id", "description?", "severity?", "timeline_notes?" }`
- Response: `201` with incident object

### GET /api/v1/incidents/{id}
Get incident by ID.
- Response: `200` or `404`

### PATCH /api/v1/incidents/{id}
Update an incident (status transitions, severity, timeline).
- Body: `{ "title?", "description?", "severity?", "status?", "timeline_notes?" }`
- Response: `200` with updated incident

### DELETE /api/v1/incidents/{id}
Soft delete an incident.
- Response: `200` with message

### GET /api/v1/incidents/{id}/comments
List comments on an incident.
- Response: `200` with paginated comments

### POST /api/v1/incidents/{id}/comments
Add a comment to an incident.
- Body: `{ "body" }`
- Response: `201` with comment object

### GET /api/v1/admin/users
List all users (admin only).
- Response: `200` with paginated user list
- Errors: `403`

### POST /api/v1/admin/users/{id}/deactivate
Deactivate a user (admin only).
- Response: `200` with message
- Errors: `403`, `404`

### GET /api/v1/admin/audit-logs
View audit logs (admin only).
- Query: `page`, `page_size`, `entity_type`
- Response: `200` with paginated audit logs
- Errors: `403`

### GET /health
Health check for database and Redis connectivity.
- Response: `200` with status object

### GET /metrics
Application metrics (request counts, errors, latency).
- Response: `200` with metrics object
