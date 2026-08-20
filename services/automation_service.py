"""Automation Engine

Implements real, executable business workflows. Each automation writes
an AutomationLog entry (Running -> Success/Failed) and, where useful,
notifications, AI-generated recommendations, or new records - not just
placeholder text.
"""
import json
from datetime import datetime, timezone, date

from models.task import Task
from models.project import Project
from models.risk import Risk
from models.goal import Goal
from models.meeting import Meeting
from models.notification import Notification
from models.automation_log import AutomationLog
from services import business_ai, ai_router


def _start_log(db, name, trigger):
    log = AutomationLog(automation_name=name, trigger=trigger, status="Running",
                         started_at=datetime.now(timezone.utc))
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def _finish_log(db, log, status, result, ai_provider_used=""):
    log.status = status
    log.result = result
    log.ai_provider_used = ai_provider_used
    log.finished_at = datetime.now(timezone.utc)
    db.commit()


def _notify(db, message, ntype="info", related_entity="", related_id=None):
    n = Notification(message=message, type=ntype, related_entity=related_entity, related_id=related_id)
    db.add(n)
    db.commit()


def _today():
    return date.today()


def _parse_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


# ------------------------------------------------------------------
# Automation 1: overdue task detection
# ------------------------------------------------------------------
async def check_overdue_tasks(db, requested_provider=None):
    log = _start_log(db, "Overdue Task Detection", "Scheduled scan for overdue tasks")
    try:
        today = _today()
        overdue = []
        for t in db.query(Task).filter(Task.status != "Completed").all():
            d = _parse_date(t.due_date)
            if d and d < today:
                overdue.append(t)

        if not overdue:
            _finish_log(db, log, "Success", "No overdue tasks found.")
            return {"log": log.to_dict(), "overdue_count": 0}

        provider_used = ""
        for t in overdue:
            _notify(db, f"Task '{t.title}' is overdue (was due {t.due_date}).", "warning", "task", t.id)
            try:
                system_prompt = ("You are an operations analyst. A task is overdue. In one or two "
                                  "sentences, recommend what the team should do about it.")
                user_prompt = f"Task: {t.title}. Description: {t.description or 'N/A'}. Priority: {t.priority}. Due: {t.due_date}."
                result = await ai_router.run_ai(db, "task_prioritize", system_prompt, user_prompt,
                                                 requested_provider=requested_provider, max_tokens=150)
                t.ai_reason = f"[Overdue automation] {result['text']}"
                provider_used = result["provider_label"]
                db.commit()
            except ai_router.AllProvidersUnavailableError:
                pass

        _finish_log(db, log, "Success",
                    f"Flagged {len(overdue)} overdue task(s) and generated recommendations.",
                    provider_used)
        return {"log": log.to_dict(), "overdue_count": len(overdue)}
    except Exception as e:
        _finish_log(db, log, "Failed", f"Automation error: {e}")
        raise


# ------------------------------------------------------------------
# Automation 2: project deadline approaching
# ------------------------------------------------------------------
async def check_project_deadlines(db, days_threshold=7, requested_provider=None):
    log = _start_log(db, "Project Deadline Monitor", "Scheduled scan for approaching deadlines")
    try:
        today = _today()
        at_risk = []
        for p in db.query(Project).filter(Project.status.in_(["Planning", "Active", "On Hold"])).all():
            d = _parse_date(p.deadline)
            if d and 0 <= (d - today).days <= days_threshold:
                at_risk.append(p)

        if not at_risk:
            _finish_log(db, log, "Success", "No projects approaching deadline.")
            return {"log": log.to_dict(), "at_risk_count": 0}

        provider_used = ""
        for p in at_risk:
            incomplete = [t for t in p.tasks if t.status != "Completed"]
            _notify(db, f"Project '{p.name}' deadline is approaching ({p.deadline}), "
                        f"{len(incomplete)} task(s) still incomplete.", "warning", "project", p.id)
            try:
                result = await business_ai.ai_project_review(db, p, requested_provider=requested_provider)
                provider_used = result["provider_label"]
            except ai_router.AllProvidersUnavailableError:
                pass

        _finish_log(db, log, "Success",
                    f"{len(at_risk)} project(s) flagged as approaching deadline; AI review generated where available.",
                    provider_used)
        return {"log": log.to_dict(), "at_risk_count": len(at_risk)}
    except Exception as e:
        _finish_log(db, log, "Failed", f"Automation error: {e}")
        raise


# ------------------------------------------------------------------
# Automation 3: high-risk item created
# ------------------------------------------------------------------
async def handle_high_risk(db, risk_id, requested_provider=None):
    log = _start_log(db, "High-Risk Mitigation", f"Risk #{risk_id} created or escalated")
    try:
        risk = db.query(Risk).filter(Risk.id == risk_id).first()
        if not risk:
            _finish_log(db, log, "Failed", "Risk not found.")
            return {"log": log.to_dict()}

        score = (risk.probability or 0) * (risk.impact or 0)
        if score < 10:
            _finish_log(db, log, "Success", f"Risk score {score} below high-risk threshold; no action taken.")
            return {"log": log.to_dict(), "triggered": False}

        try:
            result = await business_ai.ai_risk_analysis(db, risk, requested_provider=requested_provider)
            provider_used = result["provider_label"]
            _notify(db, f"High-risk item detected: '{risk.title}' (score {score}). AI mitigation plan generated.",
                    "critical", "risk", risk.id)
            _finish_log(db, log, "Success", "AI risk analysis generated and saved.", provider_used)
            return {"log": log.to_dict(), "triggered": True, "analysis": result["analysis"]}
        except ai_router.AllProvidersUnavailableError as e:
            _notify(db, f"High-risk item detected: '{risk.title}' (score {score}). "
                        "AI analysis unavailable - all providers failed.", "critical", "risk", risk.id)
            _finish_log(db, log, "Failed", str(e))
            return {"log": log.to_dict(), "triggered": True, "analysis": None}
    except Exception as e:
        _finish_log(db, log, "Failed", f"Automation error: {e}")
        raise


# ------------------------------------------------------------------
# Automation 4: KPI below target
# ------------------------------------------------------------------
async def check_kpi_below_target(db, requested_provider=None):
    log = _start_log(db, "KPI Performance Monitor", "Scheduled scan for underperforming KPIs")
    try:
        today = _today()
        underperforming = []
        for g in db.query(Goal).all():
            if not g.target:
                continue
            progress = (g.current_value / g.target) * 100
            deadline = _parse_date(g.deadline)
            expected_progress = 100
            if deadline:
                start_estimate = deadline
                # simple heuristic: if we don't know the start, just flag anything under 50% with < 30 days left
                days_left = (deadline - today).days
                if days_left <= 30 and progress < 70:
                    underperforming.append(g)
                    continue
            if progress < 40:
                underperforming.append(g)

        if not underperforming:
            _finish_log(db, log, "Success", "All KPIs are on track.")
            return {"log": log.to_dict(), "underperforming_count": 0}

        provider_used = ""
        for g in underperforming:
            _notify(db, f"KPI '{g.name}' is below target ({g.current_value}/{g.target} {g.unit}).",
                    "warning", "goal", g.id)
            try:
                result = await business_ai.ai_kpi_analysis(db, g, requested_provider=requested_provider)
                provider_used = result["provider_label"]
            except ai_router.AllProvidersUnavailableError:
                pass

        _finish_log(db, log, "Success",
                    f"{len(underperforming)} KPI(s) flagged as underperforming; improvement recommendations generated.",
                    provider_used)
        return {"log": log.to_dict(), "underperforming_count": len(underperforming)}
    except Exception as e:
        _finish_log(db, log, "Failed", f"Automation error: {e}")
        raise


# ------------------------------------------------------------------
# Automation 5: meeting saved -> extract action items -> create tasks
# ------------------------------------------------------------------
async def process_meeting_action_items(db, meeting_id, requested_provider=None):
    log = _start_log(db, "Meeting Action Item Extractor", f"Meeting #{meeting_id} saved")
    try:
        meeting = db.query(Meeting).filter(Meeting.id == meeting_id).first()
        if not meeting:
            _finish_log(db, log, "Failed", "Meeting not found.")
            return {"log": log.to_dict()}

        try:
            result = await business_ai.ai_meeting_analysis(db, meeting, requested_provider=requested_provider)
        except ai_router.AllProvidersUnavailableError as e:
            _finish_log(db, log, "Failed", str(e))
            return {"log": log.to_dict(), "tasks_created": 0}

        action_items = []
        try:
            action_items = json.loads(meeting.ai_action_items or "[]")
        except json.JSONDecodeError:
            action_items = []

        created = 0
        for item in action_items:
            title = item.get("item") if isinstance(item, dict) else str(item)
            if not title:
                continue
            due = item.get("deadline") if isinstance(item, dict) else ""
            due = due if due and due != "not specified" else ""
            task = Task(
                title=title[:290],
                description=f"Auto-created from meeting '{meeting.title}' action items.",
                status="Todo",
                priority="Medium",
                due_date=due,
                tags="ai-generated, meeting-follow-up",
            )
            db.add(task)
            created += 1
        db.commit()

        _notify(db, f"Meeting '{meeting.title}' analyzed - {created} action item task(s) created.",
                "success", "meeting", meeting.id)
        _finish_log(db, log, "Success", f"Created {created} task(s) from meeting action items.",
                    result["provider_label"])
        return {"log": log.to_dict(), "tasks_created": created, "meeting": meeting.to_dict()}
    except Exception as e:
        _finish_log(db, log, "Failed", f"Automation error: {e}")
        raise


AUTOMATIONS = {
    "check_overdue_tasks": {
        "name": "Overdue Task Detection",
        "description": "Detects overdue tasks, analyzes them with AI, and generates recommendations.",
        "run": check_overdue_tasks,
    },
    "check_project_deadlines": {
        "name": "Project Deadline Monitor",
        "description": "Detects projects approaching their deadline and runs an AI project review.",
        "run": check_project_deadlines,
    },
    "check_kpi_below_target": {
        "name": "KPI Performance Monitor",
        "description": "Detects KPIs falling below target and generates AI improvement recommendations.",
        "run": check_kpi_below_target,
    },
}
