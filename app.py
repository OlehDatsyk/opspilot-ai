"""OpsPilot AI - Intelligent Startup Operations Platform

FastAPI backend. Run locally with:
    uvicorn app:app --host 127.0.0.1 --port 8000 --reload

Or in production (e.g. Render):
    uvicorn app:app --host 0.0.0.0 --port $PORT
"""
import os
from datetime import datetime, timezone

from dotenv import load_dotenv

load_dotenv()  # Must happen before any service reads os.environ for API keys

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from database.database import init_db, get_db, engine
from models.task import Task
from models.project import Project
from models.team import TeamMember
from models.meeting import Meeting
from models.goal import Goal
from models.risk import Risk
from models.idea import Idea
from models.notification import Notification
from models.automation_log import AutomationLog
from models.ai_log import AILog

import schemas
from services import ai_router, task_service, business_ai, automation_service, analytics_service

APP_NAME = os.environ.get("APP_NAME", "OpsPilot AI")

# Runtime-editable settings (seeded from env, changeable via Settings page)
RUNTIME_SETTINGS = {
    "app_name": APP_NAME,
    "default_ai_provider": os.environ.get("DEFAULT_AI_PROVIDER", "automatic"),
    "auto_fallback": os.environ.get("AUTO_FALLBACK", "true").lower() != "false",
}

app = FastAPI(title=APP_NAME, description="Intelligent Startup Operations Platform")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


@app.on_event("startup")
def on_startup():
    init_db(seed_demo_data=True)


def _effective_provider(requested: str | None) -> str | None:
    if not requested or requested == "automatic":
        return RUNTIME_SETTINGS.get("default_ai_provider", "automatic")
    return requested


def _ai_error_response(e: ai_router.AllProvidersUnavailableError):
    return {
        "error": "all_providers_unavailable",
        "message": "All configured AI providers are unavailable. "
                    + " ".join(f"{a['provider'].title()}: {a['message']}" for a in e.attempts),
        "attempts": e.attempts,
    }


# =====================================================================
# Frontend
# =====================================================================
@app.get("/")
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "app_name": RUNTIME_SETTINGS["app_name"]})


@app.get("/api/health")
def health():
    return {"status": "healthy", "app": RUNTIME_SETTINGS["app_name"], "time": datetime.now(timezone.utc).isoformat()}


# =====================================================================
# Tasks
# =====================================================================
@app.get("/api/tasks")
def list_tasks(db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.created_at.desc()).all()
    return [t.to_dict() for t in tasks]


@app.post("/api/tasks")
def create_task(payload: schemas.TaskCreate, db: Session = Depends(get_db)):
    task = Task(**payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task.to_dict()


@app.put("/api/tasks/{task_id}")
def update_task(task_id: int, payload: schemas.TaskUpdate, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    data = payload.model_dump(exclude_unset=True)
    was_completed = task.status == "Completed"
    for k, v in data.items():
        setattr(task, k, v)
    if data.get("status") == "Completed" and not was_completed:
        task.completed_at = datetime.now(timezone.utc)
    elif data.get("status") and data.get("status") != "Completed":
        task.completed_at = None
    db.commit()
    db.refresh(task)
    return task.to_dict()


@app.delete("/api/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    db.delete(task)
    db.commit()
    return {"success": True}


# =====================================================================
# Projects
# =====================================================================
@app.get("/api/projects")
def list_projects(db: Session = Depends(get_db)):
    return [p.to_dict() for p in db.query(Project).order_by(Project.created_at.desc()).all()]


@app.post("/api/projects")
def create_project(payload: schemas.ProjectCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    member_ids = data.pop("team_member_ids", []) or []
    project = Project(**data)
    if member_ids:
        project.team_members = db.query(TeamMember).filter(TeamMember.id.in_(member_ids)).all()
    db.add(project)
    db.commit()
    db.refresh(project)
    return project.to_dict()


@app.put("/api/projects/{project_id}")
def update_project(project_id: int, payload: schemas.ProjectUpdate, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    data = payload.model_dump(exclude_unset=True)
    member_ids = data.pop("team_member_ids", None)
    for k, v in data.items():
        setattr(project, k, v)
    if member_ids is not None:
        project.team_members = db.query(TeamMember).filter(TeamMember.id.in_(member_ids)).all()
    db.commit()
    db.refresh(project)
    return project.to_dict()


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    db.delete(project)
    db.commit()
    return {"success": True}


# =====================================================================
# Team
# =====================================================================
@app.get("/api/team")
def list_team(db: Session = Depends(get_db)):
    return [m.to_dict() for m in db.query(TeamMember).order_by(TeamMember.created_at.desc()).all()]


@app.post("/api/team")
def create_team_member(payload: schemas.TeamMemberCreate, db: Session = Depends(get_db)):
    member = TeamMember(**payload.model_dump())
    db.add(member)
    db.commit()
    db.refresh(member)
    return member.to_dict()


@app.put("/api/team/{member_id}")
def update_team_member(member_id: int, payload: schemas.TeamMemberUpdate, db: Session = Depends(get_db)):
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(member, k, v)
    db.commit()
    db.refresh(member)
    return member.to_dict()


@app.delete("/api/team/{member_id}")
def delete_team_member(member_id: int, db: Session = Depends(get_db)):
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found.")
    db.delete(member)
    db.commit()
    return {"success": True}


# =====================================================================
# Meetings
# =====================================================================
@app.get("/api/meetings")
def list_meetings(db: Session = Depends(get_db)):
    return [m.to_dict() for m in db.query(Meeting).order_by(Meeting.created_at.desc()).all()]


@app.post("/api/meetings")
def create_meeting(payload: schemas.MeetingCreate, db: Session = Depends(get_db)):
    meeting = Meeting(**payload.model_dump())
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting.to_dict()


@app.put("/api/meetings/{meeting_id}")
def update_meeting(meeting_id: int, payload: schemas.MeetingUpdate, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(meeting, k, v)
    db.commit()
    db.refresh(meeting)
    return meeting.to_dict()


@app.delete("/api/meetings/{meeting_id}")
def delete_meeting(meeting_id: int, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    db.delete(meeting)
    db.commit()
    return {"success": True}


# =====================================================================
# Goals / KPIs
# =====================================================================
@app.get("/api/goals")
def list_goals(db: Session = Depends(get_db)):
    return [g.to_dict() for g in db.query(Goal).order_by(Goal.created_at.desc()).all()]


@app.post("/api/goals")
def create_goal(payload: schemas.GoalCreate, db: Session = Depends(get_db)):
    goal = Goal(**payload.model_dump())
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal.to_dict()


@app.put("/api/goals/{goal_id}")
def update_goal(goal_id: int, payload: schemas.GoalUpdate, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(goal, k, v)
    db.commit()
    db.refresh(goal)
    return goal.to_dict()


@app.delete("/api/goals/{goal_id}")
def delete_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    db.delete(goal)
    db.commit()
    return {"success": True}


# =====================================================================
# Risks
# =====================================================================
@app.get("/api/risks")
def list_risks(db: Session = Depends(get_db)):
    return [r.to_dict() for r in db.query(Risk).order_by(Risk.created_at.desc()).all()]


@app.post("/api/risks")
async def create_risk(payload: schemas.RiskCreate, db: Session = Depends(get_db)):
    risk = Risk(**payload.model_dump())
    db.add(risk)
    db.commit()
    db.refresh(risk)
    # Automation 3: high-risk items automatically trigger AI mitigation analysis
    try:
        await automation_service.handle_high_risk(db, risk.id)
    except Exception:
        pass
    db.refresh(risk)
    return risk.to_dict()


@app.put("/api/risks/{risk_id}")
def update_risk(risk_id: int, payload: schemas.RiskUpdate, db: Session = Depends(get_db)):
    risk = db.query(Risk).filter(Risk.id == risk_id).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(risk, k, v)
    db.commit()
    db.refresh(risk)
    return risk.to_dict()


@app.delete("/api/risks/{risk_id}")
def delete_risk(risk_id: int, db: Session = Depends(get_db)):
    risk = db.query(Risk).filter(Risk.id == risk_id).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found.")
    db.delete(risk)
    db.commit()
    return {"success": True}


# =====================================================================
# Ideas
# =====================================================================
@app.get("/api/ideas")
def list_ideas(db: Session = Depends(get_db)):
    return [i.to_dict() for i in db.query(Idea).order_by(Idea.created_at.desc()).all()]


@app.post("/api/ideas")
def create_idea(payload: schemas.IdeaCreate, db: Session = Depends(get_db)):
    idea = Idea(**payload.model_dump())
    db.add(idea)
    db.commit()
    db.refresh(idea)
    return idea.to_dict()


@app.put("/api/ideas/{idea_id}")
def update_idea(idea_id: int, payload: schemas.IdeaUpdate, db: Session = Depends(get_db)):
    idea = db.query(Idea).filter(Idea.id == idea_id).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found.")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(idea, k, v)
    db.commit()
    db.refresh(idea)
    return idea.to_dict()


@app.delete("/api/ideas/{idea_id}")
def delete_idea(idea_id: int, db: Session = Depends(get_db)):
    idea = db.query(Idea).filter(Idea.id == idea_id).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found.")
    db.delete(idea)
    db.commit()
    return {"success": True}


# =====================================================================
# AI Operations
# =====================================================================
@app.get("/api/ai/providers")
def ai_providers():
    return ai_router.get_provider_status()


@app.post("/api/ai/test/{provider}")
async def ai_test_provider(provider: str):
    if provider == "all":
        results = {}
        for key in ai_router.PROVIDERS:
            results[key] = await ai_router.test_provider(key)
        return results
    if provider not in ai_router.PROVIDERS:
        raise HTTPException(status_code=404, detail=f"Unknown provider '{provider}'.")
    return await ai_router.test_provider(provider)


@app.post("/api/ai/prioritize")
async def ai_prioritize(payload: schemas.TaskPrioritizeRequest, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == payload.task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    try:
        return await task_service.ai_prioritize_task(db, task, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.put("/api/tasks/{task_id}/ai-recommendation")
def apply_task_recommendation(task_id: int, payload: schemas.TaskRecommendationDecision, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    return task_service.apply_recommendation(db, task, payload.accept)


@app.post("/api/ai/project-review")
async def ai_project_review(payload: schemas.ProjectReviewRequest, db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == payload.project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        return await business_ai.ai_project_review(db, project, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.post("/api/ai/workload-analysis")
async def ai_workload_analysis(payload: schemas.WorkloadAnalysisRequest, db: Session = Depends(get_db)):
    members = db.query(TeamMember).all()
    if not members:
        raise HTTPException(status_code=400, detail="No team members to analyze.")
    try:
        return await business_ai.ai_workload_analysis(db, members, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.post("/api/ai/meeting-analysis")
async def ai_meeting_analysis(payload: schemas.MeetingAnalysisRequest, db: Session = Depends(get_db)):
    meeting = db.query(Meeting).filter(Meeting.id == payload.meeting_id).first()
    if not meeting:
        raise HTTPException(status_code=404, detail="Meeting not found.")
    try:
        result = await business_ai.ai_meeting_analysis(db, meeting, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])
    # Automation 5: auto-create tasks from extracted action items
    try:
        await automation_service.process_meeting_action_items(db, meeting.id, _effective_provider(payload.provider))
    except Exception:
        pass
    return result


@app.post("/api/ai/kpi-analysis")
async def ai_kpi_analysis(payload: schemas.KPIAnalysisRequest, db: Session = Depends(get_db)):
    goal = db.query(Goal).filter(Goal.id == payload.goal_id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found.")
    try:
        return await business_ai.ai_kpi_analysis(db, goal, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.post("/api/ai/risk-analysis")
async def ai_risk_analysis(payload: schemas.RiskAnalysisRequest, db: Session = Depends(get_db)):
    risk = db.query(Risk).filter(Risk.id == payload.risk_id).first()
    if not risk:
        raise HTTPException(status_code=404, detail="Risk not found.")
    try:
        return await business_ai.ai_risk_analysis(db, risk, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.post("/api/ai/idea-evaluation")
async def ai_idea_evaluation(payload: schemas.IdeaEvaluationRequest, db: Session = Depends(get_db)):
    idea = db.query(Idea).filter(Idea.id == payload.idea_id).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found.")
    try:
        return await business_ai.ai_evaluate_idea(db, idea, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.post("/api/ai/assistant")
async def ai_assistant(payload: schemas.AssistantRequest, db: Session = Depends(get_db)):
    context = {
        "tasks": [t.to_dict() for t in db.query(Task).all()],
        "projects": [p.to_dict() for p in db.query(Project).all()],
        "team": [m.to_dict() for m in db.query(TeamMember).all()],
        "risks": [r.to_dict() for r in db.query(Risk).all()],
        "goals": [g.to_dict() for g in db.query(Goal).all()],
        "meetings": [m.to_dict() for m in db.query(Meeting).all()][:10],
    }
    try:
        return await business_ai.ai_assistant(db, payload.question, context, _effective_provider(payload.provider))
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


@app.post("/api/ai/analyze")
async def ai_analyze(payload: schemas.GenericAnalyzeRequest, db: Session = Depends(get_db)):
    """General-purpose AI analysis endpoint for ad-hoc business questions/text."""
    system_prompt = ("You are the OpsPilot AI business analyst. Provide a clear, structured, "
                      "actionable response in markdown. Keep it under 350 words.")
    try:
        result = await ai_router.run_ai(db, "assistant", system_prompt, payload.prompt,
                                         requested_provider=_effective_provider(payload.provider), max_tokens=700)
        return {"analysis": result["text"], "provider": result["provider"], "provider_label": result["provider_label"],
                "fallback_used": result["fallback_used"], "original_provider": result["original_provider"]}
    except ai_router.AllProvidersUnavailableError as e:
        raise HTTPException(status_code=502, detail=_ai_error_response(e)["message"])


# =====================================================================
# Automation
# =====================================================================
@app.get("/api/automations")
def list_automations():
    return [
        {"key": "check_overdue_tasks", "name": "Overdue Task Detection", "trigger_type": "manual/scheduled",
         "description": "Detects overdue tasks, analyzes them with AI, and generates recommendations."},
        {"key": "check_project_deadlines", "name": "Project Deadline Monitor", "trigger_type": "manual/scheduled",
         "description": "Detects projects approaching deadline and runs an AI project review."},
        {"key": "check_kpi_below_target", "name": "KPI Performance Monitor", "trigger_type": "manual/scheduled",
         "description": "Detects KPIs below target and generates AI improvement recommendations."},
        {"key": "handle_high_risk", "name": "High-Risk Mitigation", "trigger_type": "event (on risk creation)",
         "description": "Automatically analyzes newly created high-severity risks and saves a mitigation plan."},
        {"key": "process_meeting_action_items", "name": "Meeting Action Item Extractor", "trigger_type": "event (on meeting analysis)",
         "description": "Extracts action items from meeting notes and automatically creates tasks."},
    ]


@app.post("/api/automations/run")
async def run_automation(payload: schemas.AutomationRunRequest, db: Session = Depends(get_db)):
    provider = _effective_provider(payload.provider)
    try:
        if payload.name and payload.name in automation_service.AUTOMATIONS:
            result = await automation_service.AUTOMATIONS[payload.name]["run"](db, requested_provider=provider)
            return {"ran": [payload.name], "results": {payload.name: result}}
        elif payload.name:
            raise HTTPException(status_code=404, detail=f"Unknown automation '{payload.name}'.")
        else:
            results = {}
            for key, info in automation_service.AUTOMATIONS.items():
                results[key] = await info["run"](db, requested_provider=provider)
            return {"ran": list(results.keys()), "results": results}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Automation execution failed: {e}")


@app.get("/api/automations/logs")
def automation_logs(db: Session = Depends(get_db)):
    logs = db.query(AutomationLog).order_by(AutomationLog.started_at.desc()).limit(200).all()
    return [log.to_dict() for log in logs]


# =====================================================================
# Analytics / Dashboard
# =====================================================================
@app.get("/api/dashboard")
def dashboard_summary(db: Session = Depends(get_db)):
    return analytics_service.get_dashboard_summary(db)


@app.get("/api/analytics")
def analytics(db: Session = Depends(get_db)):
    return analytics_service.get_analytics(db)


# =====================================================================
# Notifications
# =====================================================================
@app.get("/api/notifications")
def list_notifications(db: Session = Depends(get_db)):
    notifs = db.query(Notification).order_by(Notification.created_at.desc()).limit(100).all()
    return [n.to_dict() for n in notifs]


@app.put("/api/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db)):
    notif = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notif:
        raise HTTPException(status_code=404, detail="Notification not found.")
    notif.is_read = True
    db.commit()
    return notif.to_dict()


@app.put("/api/notifications/read-all")
def mark_all_notifications_read(db: Session = Depends(get_db)):
    db.query(Notification).update({Notification.is_read: True})
    db.commit()
    return {"success": True}


# =====================================================================
# Settings
# =====================================================================
@app.get("/api/settings")
def get_settings():
    return {
        **RUNTIME_SETTINGS,
        "providers": ai_router.get_provider_status(),
    }


@app.put("/api/settings")
def update_settings(payload: schemas.SettingsUpdate):
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        RUNTIME_SETTINGS[k] = v
    return {
        **RUNTIME_SETTINGS,
        "providers": ai_router.get_provider_status(),
    }


# =====================================================================
# AI logs (used by AI Operations Center for recent activity)
# =====================================================================
@app.get("/api/ai/logs")
def ai_logs(db: Session = Depends(get_db)):
    logs = db.query(AILog).order_by(AILog.timestamp.desc()).limit(100).all()
    return [log.to_dict() for log in logs]


# =====================================================================
# Global error handling - never expose stack traces to the frontend
# =====================================================================
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    import logging
    logging.exception("Unhandled server error")
    return JSONResponse(status_code=500, content={"detail": "An internal server error occurred. Please try again."})


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
