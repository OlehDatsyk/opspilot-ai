# OpsPilot AI - Architecture

This document explains how OpsPilot AI is put together: the request lifecycle, the AI provider/fallback system, the database design, the automation engine, and the frontend architecture.

## Table of Contents

1. [High-Level Overview](#high-level-overview)
2. [Request Lifecycle](#request-lifecycle)
3. [Backend Architecture](#backend-architecture)
4. [AI Provider Architecture](#ai-provider-architecture)
5. [AI Fallback Logic](#ai-fallback-logic)
6. [Database Architecture](#database-architecture)
7. [Automation Engine Architecture](#automation-engine-architecture)
8. [Frontend Architecture](#frontend-architecture)
9. [Deployment Architecture](#deployment-architecture)
10. [Design Decisions & Trade-offs](#design-decisions--trade-offs)

---

## High-Level Overview

OpsPilot AI is a single-process, monolithic FastAPI application. There is no separate frontend build, no microservices, and no message queue - deliberately, so it stays easy to run locally with a `.bat`/shell script and easy to deploy to a single Render web service.

```
┌─────────────────────────────────────────────────────────────────┐
│  Browser                                                         │
│  templates/index.html (shell) + static/js/app.js (SPA logic)     │
│  fetch() -> JSON REST API                                         │
└───────────────────────────────┬───────────────────────────────────┘
                                 │ HTTP
┌───────────────────────────────▼───────────────────────────────────┐
│  FastAPI app (app.py)                                             │
│  ┌───────────────┐  ┌────────────────┐  ┌───────────────────────┐ │
│  │ schemas.py     │  │ models/*.py     │  │ services/              │ │
│  │ (Pydantic I/O) │  │ (SQLAlchemy ORM)│  │  ai_router.py           │ │
│  └───────────────┘  └────────────────┘  │  openai/claude/gemini_  │ │
│                                          │  service.py              │ │
│                                          │  business_ai.py          │ │
│                                          │  task_service.py         │ │
│                                          │  automation_service.py   │ │
│                                          │  analytics_service.py    │ │
│                                          └───────────────────────┘ │
└───────────────────────────────┬───────────────────────────────────┘
                                 │ SQLAlchemy ORM
┌───────────────────────────────▼───────────────────────────────────┐
│  SQLite database (data/opspilot.db) - auto-created on first run   │
└─────────────────────────────────────────────────────────────────┘
                                 │ HTTPS (httpx)
┌───────────────────────────────▼───────────────────────────────────┐
│  OpenAI API   │   Anthropic Claude API   │   Google Gemini API     │
└─────────────────────────────────────────────────────────────────┘
```

## Request Lifecycle

A typical AI-powered request - e.g. clicking **AI Prioritize** on a task - flows like this:

1. `static/js/app.js` calls `POST /api/ai/prioritize` with `{ task_id, provider }`.
2. `app.py` validates the body against `schemas.TaskPrioritizeRequest`, loads the `Task` row via SQLAlchemy, and calls `task_service.ai_prioritize_task(db, task, provider)`.
3. `task_service.py` builds a grounded prompt from the task's real fields (title, description, status, project, assignee) and calls `ai_router.run_ai(db, "task_prioritize", system_prompt, user_prompt, provider)`.
4. `ai_router.py` resolves the provider order for the `task_prioritize` operation, then calls each configured provider's `generate()` in order until one succeeds, logging every attempt to the `ai_logs` table.
5. The winning provider's raw text is parsed (`extract_json`) into a structured recommendation, saved onto the `Task` row (`ai_priority`, `ai_urgency`, `ai_effort_hours`, `ai_reason`), and returned to the frontend with metadata: `provider`, `fallback_used`, `original_provider`.
6. The frontend renders the recommendation with an **Accept / Reject** choice; accepting calls `PUT /api/tasks/{id}/ai-recommendation`, which copies `ai_priority` into the task's real `priority` field.

Every other AI feature (project review, workload analysis, meeting analysis, KPI analysis, risk analysis, idea evaluation, the assistant) follows the same shape: build a prompt from real database rows -> route through `ai_router.run_ai()` -> parse/save the result -> return provider metadata to the frontend.

## Backend Architecture

| Layer | Responsibility |
|---|---|
| `app.py` | Route definitions, request validation via `schemas.py`, dependency-injected DB sessions, top-level error handling |
| `schemas.py` | Pydantic models for every request body (Create/Update variants per entity) |
| `models/*.py` | SQLAlchemy ORM models, one file per entity, each with a `to_dict()` for clean JSON serialization (including computed fields like `progress` and `risk_score`) |
| `database/database.py` | Engine/session factory, `init_db()` which creates tables and seeds demo data on a brand-new database |
| `database/seed.py` | One-time demo data (a few tasks/projects/people) so the dashboard isn't empty on first run |
| `services/ai_router.py` | Provider selection, fallback orchestration, AI call logging |
| `services/openai_service.py`, `claude_service.py`, `gemini_service.py` | One HTTP client each, sharing a common `generate()` contract and a shared set of typed exceptions |
| `services/business_ai.py` | Prompt construction + response parsing for project review, workload analysis, meeting analysis, KPI analysis, risk analysis, idea evaluation, and the assistant |
| `services/task_service.py` | Prompt construction + response parsing for task prioritization, plus the accept/reject workflow |
| `services/automation_service.py` | The five automation workflows, each producing an `AutomationLog` row |
| `services/analytics_service.py` | Aggregates dashboard and analytics numbers directly from the database - nothing is hardcoded |

## AI Provider Architecture

Each of the three provider services exposes the same async interface:

```python
async def generate(system_prompt: str, user_prompt: str, max_tokens=900, temperature=0.4) -> dict:
    # returns {"text": "...", "response_time_ms": 123.4}
    # raises a subclass of AIProviderError on any failure
```

Shared exception types (`services/ai_exceptions.py`) let the router treat every provider identically regardless of vendor-specific error formats:

| Exception | Meaning |
|---|---|
| `NotConfiguredError` | No API key set for this provider |
| `AuthenticationError` | Key present but invalid/unauthorized (HTTP 401/403) |
| `RateLimitError` | HTTP 429, not quota-related |
| `QuotaExceededError` | Billing/credits/quota exhausted |
| `TimeoutErrorAI` | Request exceeded the 30s client timeout |
| `NetworkErrorAI` | DNS/connection failure, proxy rejection, etc. |
| `InvalidResponseError` | HTTP 200 but an unparseable/empty body |
| `APIError` | Any other 4xx/5xx from the provider |

Each provider also has a distinct **primary role** so the app demonstrates genuine multi-model architecture, not three redundant calls to the same prompt:

| Provider | Primary role | Model (default, overridable via env) |
|---|---|---|
| OpenAI | Business planning, task prioritization, KPI analysis | `gpt-4o-mini` |
| Claude | Long-form business/project/risk analysis, strategic reasoning | `claude-sonnet-4-5-20250929` |
| Gemini | Idea evaluation, summarization, operational suggestions | `gemini-2.0-flash` |

All three remain fully interchangeable through the router - any provider can serve any operation if it's next in the fallback order.

## AI Fallback Logic

`services/ai_router.py` defines `ROLE_PREFERENCE`, a per-operation ordered list of providers (e.g. `task_prioritize` -> `[openai, claude, gemini]`, `risk_analysis` -> `[claude, openai, gemini]`). `run_ai()`:

1. Resolves the provider order: if the user picked **Automatic**, use the operation's role order; if they picked a specific provider and fallback is enabled, put that provider first and append the rest of the role order; if fallback is disabled, only try the one they picked.
2. Walks the order. For each provider: skip if unconfigured (logged as `not_configured`); otherwise call `generate()`.
3. On success: log to `ai_logs` (`success=True`, response time, whether this was a fallback), and return `{ text, provider, fallback_used, original_provider }` - `fallback_used` is `True` whenever the winning provider isn't the first one actually attempted.
4. On failure: log the specific `error_type`, and continue to the next provider.
5. If every provider fails (or none are configured), raise `AllProvidersUnavailableError`, which `app.py` turns into a `502` response with a clear, human-readable summary of what each provider reported - never a stack trace.

The frontend only ever receives provider **names** and the fallback flag - never a key, a header, or anything credential-shaped.

## Database Architecture

SQLite via SQLAlchemy Core/ORM (2.0-style), file at `data/opspilot.db`, created automatically by `database.init_db()` on app startup if it doesn't exist. Swappable for Postgres in production by setting `DATABASE_URL`.

**Tables:**

- `tasks` - title, description, status, priority, due_date, tags, `project_id` FK, `assignee_id` FK, AI recommendation fields (`ai_priority`, `ai_urgency`, `ai_effort_hours`, `ai_reason`, `ai_recommendation_status`)
- `projects` - name, description, dates, status, goals, `ai_review`; many-to-many with `team_members` via `project_team`
- `team_members` - name, role, email, skills, workload %, status
- `project_team` - association table (project_id, team_member_id)
- `meetings` - title, date/time, participants, agenda, notes, AI-extracted `ai_summary`/`ai_decisions`/`ai_action_items`/`ai_follow_up`
- `goals` - name, target, current_value, unit, deadline, owner, `ai_analysis`; progress computed at serialization time
- `risks` - title, probability (1-5), impact (1-5), status, owner, mitigation_plan, `ai_analysis`; risk score computed as probability x impact
- `ideas` - title, target_customer, expected_value, estimated_difficulty, and six AI-scored fields (market potential, difficulty, business value, risk, innovation, overall)
- `notifications` - message, type, related_entity/related_id, is_read
- `automation_logs` - automation_name, trigger, status (Running/Success/Failed), result, ai_provider_used, timestamps
- `ai_logs` - timestamp, provider, operation, success, response_time_ms, error_type, fallback_used - **never** stores prompts, responses, or keys

Every model exposes a `to_dict()` that computes derived fields (progress %, risk score/level, tag lists) at read time rather than storing denormalized copies.

## Automation Engine Architecture

`services/automation_service.py` implements five real workflows. Each wraps its logic in `_start_log()` / `_finish_log()`, producing a `Running -> Success/Failed` `AutomationLog` row with a human-readable `result` string and the AI provider used (if any):

| # | Automation | Trigger | What it does |
|---|---|---|---|
| 1 | Overdue Task Detection | Manual/scheduled (Automations page -> Run Now) | Finds tasks past due and not completed, creates a `warning` notification per task, asks AI for a short recommendation per task |
| 2 | Project Deadline Monitor | Manual/scheduled | Finds projects with a deadline within 7 days, notifies, and runs a full AI project review |
| 3 | High-Risk Mitigation | Event - fires inside `POST /api/risks` right after a risk is created | If probability x impact ≥ 10, immediately runs AI risk analysis and creates a `critical` notification |
| 4 | KPI Performance Monitor | Manual/scheduled | Flags goals under 40% progress (or under 70% with ≤30 days to deadline), notifies, and runs AI KPI analysis |
| 5 | Meeting Action Item Extractor | Event - fires inside `POST /api/ai/meeting-analysis` after the AI analysis completes | Parses the AI-extracted action items JSON and creates a real `Task` row for each one |

Automations 1, 2, and 4 are exposed via `GET /api/automations` (listing) and `POST /api/automations/run` (run one or all). Automations 3 and 5 are wired directly into the relevant endpoint so they fire automatically as part of the normal user workflow, exactly as a production business-automation platform would behave.

## Frontend Architecture

No framework, no build step - `static/js/app.js` is a single vanilla-JS file (~1,000 lines) implementing a lightweight SPA:

- **Router:** `navigate(page)` swaps the active sidebar item and calls the matching `render*()` function, which fetches JSON from the API and rebuilds `#content`'s HTML.
- **API layer:** one `api(method, path, body)` helper wraps `fetch`, throws a clean `Error` with the backend's `detail` message on any non-2xx response, and every AI request goes through `withProvider()` so the currently-selected provider always rides along.
- **Modals:** a single `openModal()`/`closeModal()` pair renders forms and AI results into `#modalRoot`; there is no per-feature modal markup duplicated in the HTML.
- **Charts:** Chart.js (vendored locally under `static/js/vendor/`, not loaded from a CDN, so the dashboard works even with no outbound internet access) renders doughnut/bar charts from `/api/analytics` data.
- **State:** a small in-memory `state` object holds the current page, selected AI provider, and cached lookups (team/projects) used to populate `<select>` options in modals - nothing persisted beyond the current tab except the light/dark theme preference (`localStorage`, non-critical UI preference only).

## Deployment Architecture

**Local (Windows/macOS):** `Start App.bat` / `Start App (Mac)` create a venv, install `requirements.txt`, create `.env` from `.env.example` if missing, launch `uvicorn app:app --host 127.0.0.1 --port 8000 --reload`, poll `/api/health` until ready, then open the browser.

**Render:** `render.yaml` declares a single `web` service: `pip install -r requirements.txt` as the build command, `uvicorn app:app --host 0.0.0.0 --port $PORT` as the start command, `/api/health` as the health check path, and every AI key declared with `sync: false` (so Render prompts for them in the dashboard rather than expecting them in the repo). The app reads `PORT` via `os.environ.get("PORT", 8000)` - there is no hardcoded port and no `localhost`-only assumption anywhere in the startup path.

## Design Decisions & Trade-offs

- **Monolith over microservices** - a single FastAPI process is dramatically easier to run locally with a double-click script and to deploy as one Render web service, at the cost of not being independently scalable per feature. For a portfolio-scale operations tool, that trade-off is the right one.
- **SQLite over Postgres by default** - zero external dependencies for local development and grading; `DATABASE_URL` is honored if set, so swapping to managed Postgres in production is a one-line change, not a rewrite.
- **No AI vendor SDKs** - all three providers are called directly via `httpx` against their REST APIs. This keeps `requirements.txt` small, keeps behavior fully visible/auditable (no SDK internals to debug), and made it straightforward to give every provider an identical, typed error contract.
- **Vendored Chart.js instead of a CDN `<script>` tag** - removes a runtime dependency on third-party network access, which matters for restricted environments and for reliability during grading/demos.
