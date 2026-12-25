# OpsPilot AI

> **Live demo:** [opspilot-ai-7mw7.onrender.com](https://opspilot-ai-7mw7.onrender.com) · **Repository:** [OlehDatsyk/opspilot-ai](https://github.com/OlehDatsyk/opspilot-ai)
>
> Hosted on Render's free plan, so the first visit after a quiet spell can take up to a minute while the service wakes up.

**Intelligent Startup Operations** - an AI-powered operations management platform for early-stage startups.

OpsPilot AI is a full-stack web application that helps a small team manage tasks, projects, people, meetings, goals/KPIs, risks, and business ideas, with AI woven directly into the operational workflow - not bolted on as a separate chatbot. Three independent AI providers (OpenAI, Anthropic Claude, and Google Gemini) power the platform's analysis features, with automatic, transparent fallback if one provider is unavailable.

Built by **Oleh Datsyk** as Project 10 of an AI/Software Development portfolio.

## Documentation

This README is a quick overview. For everything else, see:

| Document | What's in it |
|---|---|
| **[INSTRUCTION.md](INSTRUCTION.md)** | Step-by-step setup for Windows and macOS, configuring AI provider keys, troubleshooting, GitHub upload, Render deployment |
| **[ARCHITECTURE.md](ARCHITECTURE.md)** | How the system fits together: request lifecycle, AI provider/fallback architecture, database design, automation engine, frontend design |
| **[API_DOCUMENTATION.md](API_DOCUMENTATION.md)** | Every endpoint, with request/response examples |
| **[PROJECT_REVIEW.md](PROJECT_REVIEW.md)** | Requirements checklist, what was actually tested and how, and an honest look at limitations |

## Features

- **Dashboard** with real, database-derived stats and live charts
- **Task Management** with full CRUD and **AI Prioritize** (priority, urgency, effort estimate - accept or reject)
- **Project Management** with computed progress and **AI Project Review** (status, risks, delays, next actions)
- **Team Management** with workload tracking and **AI Workload Analysis**
- **Meeting Management** with **AI Meeting Analysis** (summary, decisions, action items) that auto-creates follow-up tasks
- **Goals & KPIs** with automatic progress tracking and **AI KPI Analysis**
- **Risk Management** with probability x impact scoring and **AI Risk Analysis**, auto-triggered on high-risk creation
- **Business Ideas** with 6-dimension **AI Idea Evaluation**
- **AI Operations Center** - live provider status, one-click connectivity tests, recent AI call history (never exposes keys)
- **AI Business Assistant** grounded in your real application data
- **Automation Engine** - 5 real, executable workflows with a full audit log
- **Analytics** and an internal **Notification** feed
- **Settings** for default AI provider, fallback toggle, and app preferences

## Technology Stack

**Backend:** Python 3.11+, FastAPI, Uvicorn, Pydantic, SQLAlchemy, python-dotenv, httpx
**Frontend:** HTML5, CSS3, vanilla JavaScript (no build step, no Node.js) - Chart.js vendored locally
**Database:** SQLite (auto-created on first run; swappable for Postgres via `DATABASE_URL`)
**AI:** OpenAI API, Anthropic Claude API, Google Gemini API - called directly over HTTPS, no vendor SDKs

Full architecture details, including the AI fallback logic and database schema, are in **[ARCHITECTURE.md](ARCHITECTURE.md)**.

## Quick Start

**Windows:** double-click `Start App.bat`.
**macOS:** in Terminal, run `chmod +x "Start App (Mac)" && ./"Start App (Mac)"`.

Both scripts check Python, build a virtual environment, install dependencies, create `.env` from `.env.example` if missing, start the server, and open `http://localhost:8000` automatically. No AI keys are required to run the app - see **[INSTRUCTION.md](INSTRUCTION.md)** for full setup, key configuration, and Render deployment steps.

## Environment Variables

None are required to start the app. Copy `.env.example` to `.env` and add whichever you have:

```
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GEMINI_API_KEY=
```

**Never commit your real `.env` file to GitHub** - it's already excluded via `.gitignore`. Only `.env.example` (blank values) should ever be committed. Full key setup instructions and links to get each key are in **[INSTRUCTION.md](INSTRUCTION.md)**.

## Project Structure

```
ops-pilot-ai/
├── app.py                     FastAPI application & all API routes
├── schemas.py                 Pydantic request/response models
├── requirements.txt / .env.example / .gitignore / render.yaml
├── Start App.bat / Start App (Mac)
├── database/                  Engine, session, auto-init, demo seed
├── models/                    One SQLAlchemy model per entity
├── services/                  AI router, 3 provider clients, business logic, automations, analytics
├── templates/index.html       App shell
├── static/                    css/, js/ (app.js + vendored Chart.js)
└── data/                      opspilot.db, created automatically
```

## Security

- API keys are read only from environment variables - never hardcoded, never sent to the frontend, never logged
- `.env` is git-ignored; only `.env.example` is committed
- Errors shown to users are generic and safe; full tracebacks stay server-side only

## Credits

**OpsPilot AI - Built by Oleh Datsyk**

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Oleh Datsyk.
