# OpsPilot AI - Setup & Usage Instructions

Step-by-step instructions for running OpsPilot AI locally on Windows or macOS, configuring AI providers, uploading to GitHub, and deploying to Render.

## Table of Contents

1. [Requirements](#requirements)
2. [Windows - Quick Start](#windows--quick-start)
3. [macOS - Quick Start](#macos--quick-start)
4. [Manual Setup (Any OS)](#manual-setup-any-os)
5. [Configuring AI Providers](#configuring-ai-providers)
6. [First-Run Walkthrough](#first-run-walkthrough)
7. [Troubleshooting](#troubleshooting)
8. [Uploading to GitHub](#uploading-to-github)
9. [Deploying to Render](#deploying-to-render)

---

## Requirements

- **Python 3.11 or newer** ([python.org/downloads](https://www.python.org/downloads/)) - during install on Windows, check **"Add Python to PATH"**
- An internet connection for installing dependencies and (optionally) calling AI providers
- No Node.js, no Docker, and no external database required

## Windows - Quick Start

1. Extract the project folder anywhere (e.g. `Desktop\opspilot-ai`).
2. Double-click **`Start App.bat`**.
3. A console window titled **"OpsPilot AI - Starting Up"** walks through 7 steps:
   - Detects Python and its version
   - Creates a virtual environment in `venv\` (or repairs it if it's broken/incomplete)
   - Installs everything in `requirements.txt`
   - Creates `.env` from `.env.example` if you don't already have one, and warns you that AI features need at least one API key
   - Starts the server in its own window (`uvicorn app:app --host 127.0.0.1 --port 8000 --reload`)
   - Waits for `http://127.0.0.1:8000/api/health` to respond
   - Opens `http://localhost:8000` in Google Chrome (or your default browser if Chrome isn't installed)
4. Keep the **"OpsPilot AI Server"** window open while you use the app. Closing it (or pressing `Ctrl+C` inside it) stops the server.
5. To add AI keys later: open `.env` in the project folder with any text editor, fill in the keys you have (see [Configuring AI Providers](#configuring-ai-providers)), save, and restart `Start App.bat`.

**If it fails immediately:** the window stays open and shows a specific error (missing Python, failed dependency install, etc.) - it will never just flash and disappear.

## macOS - Quick Start

macOS usually opens an unrecognized script in a text editor when you double-click it, so run this one from Terminal:

1. Extract the project folder anywhere (e.g. `~/Desktop/opspilot-ai`).
2. Open **Terminal** and navigate into the folder:
   ```bash
   cd ~/Desktop/opspilot-ai
   ```
3. Make the script executable (first time only) and run it:
   ```bash
   chmod +x "Start App (Mac)"
   ./"Start App (Mac)"
   ```
4. The script performs the same 7 steps as the Windows version: checks Python 3, creates/repairs `venv/`, installs dependencies, creates `.env` if missing, starts the server in the background, waits for the health check, then opens `http://localhost:8000` in your default browser.
5. Keep the Terminal window open. Press `Ctrl+C` to stop the server (it cleans up automatically via a trap).
6. To add AI keys later: edit `.env` in the project folder, save, and re-run the script.

## Manual Setup (Any OS)

If you'd rather not use the start scripts:

```bash
python3 -m venv venv

# Activate it:
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows (Command Prompt)
venv\Scripts\Activate.ps1       # Windows (PowerShell)

pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# edit .env with your API keys (optional)

uvicorn app:app --host 127.0.0.1 --port 8000 --reload
```

Then open **http://localhost:8000** in a browser.

## Configuring AI Providers

Open `.env` in the project root (created automatically from `.env.example` on first run) and fill in whichever keys you have. **None are required** - the app runs fully without any of them; only the AI-powered actions need at least one.

```env
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=claude-sonnet-4-5-20250929

GEMINI_API_KEY=
GEMINI_MODEL=gemini-2.0-flash
```

**Where to get each key:**

- **OpenAI:** [platform.openai.com/api-keys](https://platform.openai.com/api-keys) -> "Create new secret key"
- **Anthropic Claude:** [console.anthropic.com/settings/keys](https://console.anthropic.com/settings/keys) -> "Create Key"
- **Google Gemini:** [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey) -> "Create API key"

After editing `.env`, **restart the app** (close the server window/Ctrl+C, then re-run the start script) - environment variables are only read at startup.

You can configure one, two, or all three providers. Go to the **AI Operations Center** page in the app and click **Test All Providers** to confirm each key works.

## First-Run Walkthrough

1. On first launch, the database (`data/opspilot.db`) is created automatically and seeded with a handful of realistic demo records (a couple of tasks, projects, team members, a meeting, goals, risks, and an idea) so the dashboard isn't empty.
2. Visit the **Dashboard** to see live stats and charts.
3. Visit **AI Operations Center** and click **Test All Providers** to confirm your `.env` keys are working (or to confirm the app correctly reports "Not Configured" if you haven't added any yet).
4. Try **AI Prioritize** on a task in the **Tasks** page, or **Evaluate Idea** on the seeded idea in **Ideas** - both work with zero configuration required beyond having at least one AI key set.
5. Create a new **Risk** with probability and impact both set to 4 or 5 - watch the **High-Risk Mitigation** automation fire automatically (check **Automations -> Automation Logs**).
6. Delete the demo data at any time from each page's **Delete** button - it's ordinary starter data, not something the app depends on.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Start App.bat` says Python not found | Install Python 3.11+ from python.org and make sure "Add Python to PATH" was checked. Restart the terminal/computer if it still isn't found. |
| macOS script opens in a text editor instead of running | Run it from Terminal instead: `./"Start App (Mac)"` (see above) |
| Dependency install fails | Check your internet connection; delete the `venv` folder and re-run the start script to rebuild it from scratch |
| Server starts but browser shows nothing | Wait a few seconds and refresh `http://localhost:8000`; check the server window/log for errors |
| AI actions say "not configured" | Add at least one API key to `.env` and restart the app |
| AI actions say "All configured AI providers are unavailable" | Your key(s) are present but invalid/expired/out of quota - check the AI Operations Center's Test buttons for the specific reason per provider |
| Port 8000 already in use | Stop whatever else is using it, or edit the `--port` value in the start script / your manual `uvicorn` command |
| Database looks stale/corrupted | Stop the server, delete `data/opspilot.db`, restart - a fresh database with demo data will be created |
| Render build fails on `pydantic-core` / mentions `maturin`, `cargo`, or `Read-only file system` | Render is building with a Python version (e.g. 3.14) that doesn't have a prebuilt wheel for `pydantic-core`, so it tries to compile it and fails. The repo includes a `.python-version` file pinning Python 3.11.9, which Render's native Python runtime reads automatically. If the build still shows a `python3.14` interpreter path, also add an environment variable `PYTHON_VERSION=3.11.9` in the Render dashboard (Environment tab) to force it, then redeploy with **Manual Deploy -> Clear build cache & deploy**. Both must point at the same repo commit that contains `.python-version` - if you're pasting these files into an existing repo, make sure they're committed and pushed before redeploying. |

## Uploading to GitHub

1. Make sure `.env` (your real keys) is **not** present in the folder you're about to commit, or that it's excluded - `.gitignore` already handles this for you.
2. From the project folder:
   ```bash
   git init
   git add .
   git commit -m "Initial commit: OpsPilot AI"
   git branch -M main
   git remote add origin https://github.com/<your-username>/opspilot-ai.git
   git push -u origin main
   ```
3. Double-check on GitHub that no `.env` file was uploaded (only `.env.example` should be there) and that `venv/` and `data/opspilot.db` are absent.

## Deploying to Render

1. Push the repository to GitHub (above).
2. In the [Render dashboard](https://dashboard.render.com/), click **New -> Web Service** and connect your GitHub repository.
3. Render should auto-detect `render.yaml`. If configuring manually instead, use:
   - **Environment:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
4. Under **Environment**, add whichever of these you have (leave the rest unset - the app adapts automatically):
   - `OPENAI_API_KEY`, `OPENAI_MODEL`
   - `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`
   - `GEMINI_API_KEY`, `GEMINI_MODEL`
   - `APP_NAME`, `DEFAULT_AI_PROVIDER`, `AUTO_FALLBACK`
5. Click **Create Web Service**. Render builds and deploys automatically; your app will be live at `https://<your-service-name>.onrender.com`.
6. Visit `/api/health` on your live URL to confirm `{"status": "healthy"}`.

**Note on the database in production:** Render's free-tier filesystem is ephemeral across deploys, so `data/opspilot.db` will reset on redeploy. For a persistent production database, either attach a [Render Disk](https://render.com/docs/disks) mounted at the `data/` folder, or point `DATABASE_URL` at a managed Postgres instance (already supported - `database/database.py` reads `DATABASE_URL` if it's set).
