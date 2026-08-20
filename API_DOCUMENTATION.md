# OpsPilot AI - API Documentation

All endpoints are served by the single FastAPI app in `app.py`. Interactive, always-up-to-date docs are also available once the app is running:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

Base URL locally: `http://localhost:8000`. In production, your Render URL.

All request/response bodies are JSON. All list endpoints return arrays directly (no pagination wrapper) unless noted. Errors return `{"detail": "<message>"}` with an appropriate HTTP status code - never a raw stack trace.

## Table of Contents

- [Core](#core)
- [Tasks](#tasks)
- [Projects](#projects)
- [Team](#team)
- [Meetings](#meetings)
- [Goals & KPIs](#goals--kpis)
- [Risks](#risks)
- [Ideas](#ideas)
- [AI Operations](#ai-operations)
- [Automation](#automation)
- [Analytics & Dashboard](#analytics--dashboard)
- [Notifications](#notifications)
- [Settings](#settings)
- [Error Format](#error-format)

---

## Core

### `GET /`
Returns the frontend (HTML).

### `GET /api/health`
Health check used by the start scripts and Render's health check.

```json
{ "status": "healthy", "app": "OpsPilot AI", "time": "2026-08-20T08:32:09Z" }
```

---

## Tasks

### `GET /api/tasks`
Returns all tasks, newest first.

### `POST /api/tasks`
```json
{
  "title": "Prepare investor presentation",
  "description": "Build the pitch deck.",
  "status": "Todo",
  "priority": "High",
  "due_date": "2026-09-01",
  "tags": "fundraising, deck",
  "project_id": 2,
  "assignee_id": 1
}
```
`status`: `Todo | In Progress | Blocked | Completed`. `priority`: `Low | Medium | High | Critical`. All fields except `title` are optional.

**Response 200:** the created task object, e.g.
```json
{
  "id": 5, "title": "Prepare investor presentation", "description": "Build the pitch deck.",
  "status": "Todo", "priority": "High", "due_date": "2026-09-01",
  "tags": ["fundraising", "deck"], "project_id": 2, "project_name": "Seed Fundraising",
  "assignee_id": 1, "assignee_name": "Alice Chen",
  "ai_priority": "", "ai_urgency": null, "ai_effort_hours": null, "ai_reason": "",
  "ai_recommendation_status": "none",
  "created_at": "...", "updated_at": "...", "completed_at": null
}
```

### `PUT /api/tasks/{id}`
Partial update - send only the fields you want to change. Setting `status` to `Completed` automatically stamps `completed_at`; changing it away from `Completed` clears that stamp.

### `DELETE /api/tasks/{id}`
```json
{ "success": true }
```

### `PUT /api/tasks/{id}/ai-recommendation`
Accept or reject the last AI Prioritize suggestion.
```json
{ "accept": true }
```
If accepted, `task.priority` is overwritten with `task.ai_priority`.

---

## Projects

### `GET /api/projects`
Each project includes computed `progress`, `tasks_completed`, `tasks_remaining`, and `team_member_names`.

### `POST /api/projects`
```json
{
  "name": "MVP Launch",
  "description": "Ship the first public version.",
  "start_date": "2026-07-01",
  "deadline": "2026-09-01",
  "status": "Active",
  "goals": "Launch to first 100 users",
  "team_member_ids": [1, 2]
}
```
`status`: `Planning | Active | On Hold | Completed`.

### `PUT /api/projects/{id}` / `DELETE /api/projects/{id}`
Same partial-update / delete pattern as tasks. Deleting a project does not delete its tasks; they become unassigned.

---

## Team

### `GET /api/team`

### `POST /api/team`
```json
{ "name": "Ben Okafor", "role": "Lead Engineer", "email": "ben@startup.io", "skills": "Python, FastAPI", "workload": 85, "status": "Active" }
```
`status`: `Active | Away | Inactive`. `workload` is a 0-100 integer percentage set manually or via AI Workload Analysis discussion.

### `PUT /api/team/{id}` / `DELETE /api/team/{id}`

---

## Meetings

### `GET /api/meetings`

### `POST /api/meetings`
```json
{ "title": "Weekly Founders Sync", "date": "2026-08-19", "time": "10:00", "participants": "Alice Chen, Ben Okafor", "agenda": "Review progress.", "notes": "..." }
```

### `PUT /api/meetings/{id}` / `DELETE /api/meetings/{id}`

---

## Goals & KPIs

### `GET /api/goals`
Each goal includes computed `progress` (`current_value / target * 100`, clamped 0-100).

### `POST /api/goals`
```json
{ "name": "Monthly Recurring Revenue", "target": 10000, "current_value": 3200, "unit": "USD", "deadline": "2026-12-01", "owner": "Alice Chen" }
```

### `PUT /api/goals/{id}` / `DELETE /api/goals/{id}`

---

## Risks

### `GET /api/risks`
Each risk includes computed `risk_score` (`probability x impact`) and `risk_level` (`Low` <5, `Medium` 5-9, `High` 10-16, `Critical` 17+).

### `POST /api/risks`
```json
{ "title": "Key engineer dependency", "description": "...", "probability": 3, "impact": 4, "status": "Open", "owner": "Alice Chen", "mitigation_plan": "..." }
```
`probability` and `impact` are 1-5. **If the resulting score is ≥ 10, the High-Risk Mitigation automation fires automatically** and populates `ai_analysis` on the returned/subsequent-fetched object.

### `PUT /api/risks/{id}` / `DELETE /api/risks/{id}`

---

## Ideas

### `GET /api/ideas`

### `POST /api/ideas`
```json
{ "title": "Usage-based pricing tier", "description": "...", "target_customer": "Small startups", "expected_value": "Higher conversion", "estimated_difficulty": "Medium" }
```

### `PUT /api/ideas/{id}` / `DELETE /api/ideas/{id}`

---

## AI Operations

All AI action endpoints accept an optional `"provider"` field: `"automatic"` (default), `"openai"`, `"claude"`, or `"gemini"`. On success they return provider metadata:

```json
{ "provider": "claude", "provider_label": "Claude", "fallback_used": true, "original_provider": "openai", "original_provider_label": "OpenAI", "...": "operation-specific fields" }
```

On total failure they return **HTTP 502** with a clear `detail` message listing what each attempted provider reported - never a stack trace.

### `GET /api/ai/providers`
Configuration status for all three providers (no secrets).
```json
{
  "openai": { "name": "OpenAI", "configured": true, "model": "gpt-4o-mini", "roles": ["Business planning", "Task prioritization", "KPI analysis"] },
  "claude": { "...": "..." },
  "gemini": { "...": "..." }
}
```

### `POST /api/ai/test/{provider}`
`provider` is `openai`, `claude`, `gemini`, or `all`. Sends a trivial connectivity-check prompt and returns success/failure with response time.

### `POST /api/ai/prioritize`
```json
{ "task_id": 5, "provider": "automatic" }
```
Returns `{ task: {...updated task with ai_priority/ai_urgency/ai_effort_hours/ai_reason}, provider, provider_label, fallback_used, original_provider }`.

### `POST /api/ai/project-review`
```json
{ "project_id": 2, "provider": "automatic" }
```
Returns `{ analysis: "<markdown>", project: {...}, ...provider metadata }`. Saved onto `project.ai_review`.

### `POST /api/ai/workload-analysis`
```json
{ "provider": "automatic" }
```
Analyzes the whole team. Returns `{ analysis: "<markdown>", ...provider metadata }`.

### `POST /api/ai/meeting-analysis`
```json
{ "meeting_id": 3, "provider": "automatic" }
```
Returns `{ meeting: {...ai_summary, ai_decisions, ai_action_items[], ai_follow_up}, ...provider metadata }`. Also triggers the Meeting Action Item Extractor automation, which creates real `Task` rows.

### `POST /api/ai/kpi-analysis`
```json
{ "goal_id": 1, "provider": "automatic" }
```
Returns `{ analysis: "<markdown>", goal: {...}, ...provider metadata }`. Saved onto `goal.ai_analysis`.

### `POST /api/ai/risk-analysis`
```json
{ "risk_id": 1, "provider": "automatic" }
```
Returns `{ analysis: "<markdown>", risk: {...}, ...provider metadata }`. Saved onto `risk.ai_analysis`.

### `POST /api/ai/idea-evaluation`
```json
{ "idea_id": 1, "provider": "automatic" }
```
Returns `{ idea: {...ai_market_potential, ai_difficulty_score, ai_business_value, ai_risk_score, ai_innovation_score, ai_overall_score, ai_evaluation_text}, ...provider metadata }`.

### `POST /api/ai/assistant`
```json
{ "question": "What should the team focus on today?", "provider": "automatic" }
```
Answers using a live snapshot of tasks/projects/team/risks/goals/meetings. Returns `{ answer: "<markdown>", ...provider metadata }`.

### `POST /api/ai/analyze`
General-purpose AI analysis for ad-hoc text/prompts.
```json
{ "prompt": "Summarize our current risk exposure in one paragraph.", "provider": "automatic" }
```

### `GET /api/ai/logs`
Last 100 AI calls (success/failure, provider, operation, response time, error type, fallback flag). Never includes prompts, responses, or keys.

---

## Automation

### `GET /api/automations`
Lists all 5 workflows with `trigger_type` (`manual/scheduled` or `event (...)`) and a description.

### `POST /api/automations/run`
```json
{ "name": "check_overdue_tasks", "provider": "automatic" }
```
Omit `"name"` to run all manual/scheduled automations. Returns per-automation results including the created `AutomationLog`.

### `GET /api/automations/logs`
Last 200 automation runs.

---

## Analytics & Dashboard

### `GET /api/dashboard`
The 8 dashboard cards' numbers, all computed live from the database.

### `GET /api/analytics`
```json
{
  "task_completion_rate": 25.0,
  "tasks_by_priority": { "Low": 0, "Medium": 1, "High": 1, "Critical": 1 },
  "tasks_by_status": { "Todo": 2, "In Progress": 1, "Blocked": 0, "Completed": 1 },
  "project_progress": [{ "name": "MVP Launch", "progress": 25.0, "status": "Active" }],
  "risk_distribution": { "Low": 0, "Medium": 0, "High": 2, "Critical": 0 },
  "kpi_performance": [{ "name": "MRR", "progress": 32.0, "target": 10000, "current": 3200 }],
  "team_workload": [{ "name": "Ben Okafor", "workload": 85, "status": "Active" }],
  "automation_execution_count": { "total": 3, "Success": 3, "Failed": 0, "Running": 0 }
}
```

---

## Notifications

### `GET /api/notifications`
Last 100, newest first.

### `PUT /api/notifications/{id}/read`
### `PUT /api/notifications/read-all`

---

## Settings

### `GET /api/settings`
Returns runtime settings plus `providers` (same shape as `/api/ai/providers`).

### `PUT /api/settings`
```json
{ "app_name": "OpsPilot AI", "default_ai_provider": "automatic", "auto_fallback": true }
```
All fields optional; only provided fields change. These are in-memory runtime overrides seeded from environment variables - they reset to the `.env`/environment values on restart.

---

## Error Format

Every error response follows the same shape:

```json
{ "detail": "Human-readable message safe to show a user." }
```

| Status | Meaning |
|---|---|
| `404` | Entity not found (bad id) |
| `422` | Request body failed validation (Pydantic) |
| `502` | All configured/attempted AI providers failed for this request |
| `500` | Unexpected server error (generic message only; full trace goes to server logs, never the response) |
