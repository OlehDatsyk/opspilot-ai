"""Task-related business logic, including the AI Prioritize feature."""
from services import ai_router

SYSTEM_PROMPT = (
    "You are an operations analyst inside a startup operations platform called "
    "OpsPilot AI. You analyze a single task and recommend a priority, an urgency "
    "score, and an estimated effort. Always respond with ONLY a JSON object, no "
    "prose outside of it, using exactly this shape: "
    '{"priority": "Low|Medium|High|Critical", "urgency": <integer 1-10>, '
    '"estimated_effort_hours": <number>, "reason": "<one or two sentence reason>"}'
)


def _build_user_prompt(task, related_context: str = "") -> str:
    return (
        f"Task title: {task.title}\n"
        f"Description: {task.description or 'N/A'}\n"
        f"Current status: {task.status}\n"
        f"Current priority: {task.priority}\n"
        f"Due date: {task.due_date or 'not set'}\n"
        f"Project: {task.project.name if task.project else 'none'}\n"
        f"Assignee: {task.assignee.name if task.assignee else 'unassigned'}\n"
        f"{related_context}\n"
        "Analyze this task and recommend a priority, urgency, and effort estimate."
    )


async def ai_prioritize_task(db, task, requested_provider=None):
    user_prompt = _build_user_prompt(task)
    result = await ai_router.run_ai(
        db, "task_prioritize", SYSTEM_PROMPT, user_prompt,
        requested_provider=requested_provider, max_tokens=300,
    )
    parsed = ai_router.extract_json(result["text"]) or {}

    priority = parsed.get("priority") if parsed.get("priority") in ("Low", "Medium", "High", "Critical") else None
    urgency = parsed.get("urgency")
    effort = parsed.get("estimated_effort_hours")
    reason = parsed.get("reason") or result["text"]

    task.ai_priority = priority or ""
    try:
        task.ai_urgency = float(urgency) if urgency is not None else None
    except (TypeError, ValueError):
        task.ai_urgency = None
    try:
        task.ai_effort_hours = float(effort) if effort is not None else None
    except (TypeError, ValueError):
        task.ai_effort_hours = None
    task.ai_reason = reason
    task.ai_recommendation_status = "pending"
    db.commit()
    db.refresh(task)

    return {
        "task": task.to_dict(),
        "provider": result["provider"],
        "provider_label": result["provider_label"],
        "fallback_used": result["fallback_used"],
        "original_provider": result["original_provider"],
    }


def apply_recommendation(db, task, accept: bool):
    if accept:
        if task.ai_priority:
            task.priority = task.ai_priority
        task.ai_recommendation_status = "accepted"
    else:
        task.ai_recommendation_status = "rejected"
    db.commit()
    db.refresh(task)
    return task.to_dict()
