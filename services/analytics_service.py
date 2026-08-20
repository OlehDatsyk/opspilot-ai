"""Computes real, database-derived statistics for the dashboard and
analytics pages. Nothing here is hardcoded or faked."""
from sqlalchemy import func

from models.task import Task
from models.project import Project
from models.team import TeamMember
from models.risk import Risk
from models.goal import Goal
from models.meeting import Meeting
from models.idea import Idea
from models.automation_log import AutomationLog
from models.notification import Notification


def get_dashboard_summary(db):
    total_tasks = db.query(Task).count()
    completed_tasks = db.query(Task).filter(Task.status == "Completed").count()
    active_projects = db.query(Project).filter(Project.status == "Active").count()
    team_members = db.query(TeamMember).count()
    upcoming_meetings = db.query(Meeting).count()
    open_risks = db.query(Risk).filter(Risk.status == "Open").count()
    current_goals = db.query(Goal).count()
    automation_runs = db.query(AutomationLog).count()
    unread_notifications = db.query(Notification).filter(Notification.is_read.is_(False)).count()

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "task_completion_rate": round((completed_tasks / total_tasks) * 100, 1) if total_tasks else 0,
        "active_projects": active_projects,
        "total_projects": db.query(Project).count(),
        "team_members": team_members,
        "upcoming_meetings": upcoming_meetings,
        "open_risks": open_risks,
        "current_goals": current_goals,
        "automation_runs": automation_runs,
        "unread_notifications": unread_notifications,
        "total_ideas": db.query(Idea).count(),
    }


def get_analytics(db):
    tasks = db.query(Task).all()
    projects = db.query(Project).all()
    risks = db.query(Risk).all()
    goals = db.query(Goal).all()
    team_members = db.query(TeamMember).all()
    automation_logs = db.query(AutomationLog).all()

    total_tasks = len(tasks)
    completed = len([t for t in tasks if t.status == "Completed"])

    tasks_by_priority = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for t in tasks:
        if t.priority in tasks_by_priority:
            tasks_by_priority[t.priority] += 1

    tasks_by_status = {"Todo": 0, "In Progress": 0, "Blocked": 0, "Completed": 0}
    for t in tasks:
        if t.status in tasks_by_status:
            tasks_by_status[t.status] += 1

    project_progress = []
    for p in projects:
        d = p.to_dict()
        project_progress.append({"name": p.name, "progress": d["progress"], "status": p.status})

    risk_distribution = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for r in risks:
        score = (r.probability or 0) * (r.impact or 0)
        if score >= 17:
            risk_distribution["Critical"] += 1
        elif score >= 10:
            risk_distribution["High"] += 1
        elif score >= 5:
            risk_distribution["Medium"] += 1
        else:
            risk_distribution["Low"] += 1

    kpi_performance = []
    for g in goals:
        progress = round(min(100, max(0, (g.current_value / g.target) * 100)), 1) if g.target else 0
        kpi_performance.append({"name": g.name, "progress": progress, "target": g.target, "current": g.current_value})

    team_workload = [{"name": m.name, "workload": m.workload, "status": m.status} for m in team_members]

    automation_counts = {"Success": 0, "Failed": 0, "Running": 0}
    for log in automation_logs:
        if log.status in automation_counts:
            automation_counts[log.status] += 1

    return {
        "task_completion_rate": round((completed / total_tasks) * 100, 1) if total_tasks else 0,
        "tasks_by_priority": tasks_by_priority,
        "tasks_by_status": tasks_by_status,
        "project_progress": project_progress,
        "risk_distribution": risk_distribution,
        "kpi_performance": kpi_performance,
        "team_workload": team_workload,
        "automation_execution_count": {
            "total": len(automation_logs),
            **automation_counts,
        },
    }
