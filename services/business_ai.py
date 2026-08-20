"""AI-powered business analysis functions: project review, workload
analysis, meeting analysis, KPI analysis, risk analysis, idea
evaluation, and the operations assistant. Each function builds a
grounded prompt from real application data (never a generic
disconnected chatbot call) and routes it through ai_router so any
configured provider can serve the request with automatic fallback.
"""
import json

from services import ai_router

# ---------------------------------------------------------------- Project


async def ai_project_review(db, project, requested_provider=None):
    tasks = project.tasks
    total = len(tasks)
    completed = len([t for t in tasks if t.status == "Completed"])
    blocked = [t for t in tasks if t.status == "Blocked"]
    overdue = [t for t in tasks if t.status != "Completed" and t.due_date]

    system_prompt = (
        "You are a senior startup operations consultant reviewing a project inside "
        "OpsPilot AI. Provide a concise, structured review in markdown with these "
        "sections: 'Current Status', 'Risks', 'Delays', 'Recommendations', 'Next Actions'. "
        "Be specific and reference the data given. Keep it under 300 words."
    )
    user_prompt = (
        f"Project: {project.name}\n"
        f"Description: {project.description or 'N/A'}\n"
        f"Status: {project.status}\n"
        f"Start date: {project.start_date or 'N/A'}\n"
        f"Deadline: {project.deadline or 'N/A'}\n"
        f"Goals: {project.goals or 'N/A'}\n"
        f"Total tasks: {total}, Completed: {completed}, Blocked: {len(blocked)}\n"
        f"Task list: " + "; ".join(f"{t.title} [{t.status}/{t.priority}]" for t in tasks[:25])
    )

    result = await ai_router.run_ai(db, "project_review", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=700)
    project.ai_review = result["text"]
    db.commit()
    db.refresh(project)
    return {"analysis": result["text"], **_meta(result), "project": project.to_dict()}


# ---------------------------------------------------------------- Team / workload


async def ai_workload_analysis(db, team_members, requested_provider=None):
    system_prompt = (
        "You are a resource-planning analyst inside OpsPilot AI. Analyze team workload "
        "data and identify overloaded members, underutilized members, possible task "
        "redistribution, and workload risks. Respond in markdown with clear headers. "
        "Keep it under 300 words."
    )
    lines = []
    for m in team_members:
        active_tasks = [t for t in m.tasks if t.status in ("Todo", "In Progress", "Blocked")]
        lines.append(f"{m.name} ({m.role}) - workload: {m.workload}%, status: {m.status}, "
                      f"active tasks: {len(active_tasks)} "
                      f"[{', '.join(t.title for t in active_tasks[:5])}]")
    user_prompt = "Team workload snapshot:\n" + "\n".join(lines)

    result = await ai_router.run_ai(db, "workload_analysis", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=600)
    return {"analysis": result["text"], **_meta(result)}


# ---------------------------------------------------------------- Meetings


async def ai_meeting_analysis(db, meeting, requested_provider=None):
    system_prompt = (
        "You are a meeting analyst inside OpsPilot AI. Analyze the meeting notes and "
        "respond with ONLY a JSON object of exactly this shape: "
        '{"summary": "<2-3 sentence summary>", "decisions": "<key decisions made>", '
        '"action_items": [{"item": "<action>", "owner": "<responsible person or \'unassigned\'>", '
        '"deadline": "<date or \'not specified\'>"}], "follow_up": "<follow-up recommendations>"}'
    )
    user_prompt = (
        f"Meeting: {meeting.title}\n"
        f"Date: {meeting.date} {meeting.time}\n"
        f"Participants: {meeting.participants}\n"
        f"Agenda: {meeting.agenda or 'N/A'}\n"
        f"Notes: {meeting.notes or 'N/A'}\n"
        "Extract a summary, decisions, action items with owners/deadlines, and follow-up recommendations."
    )

    result = await ai_router.run_ai(db, "meeting_analysis", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=700)
    parsed = ai_router.extract_json(result["text"]) or {}

    meeting.ai_summary = parsed.get("summary", "") or result["text"]
    meeting.ai_decisions = parsed.get("decisions", "")
    meeting.ai_action_items = json.dumps(parsed.get("action_items", []))
    meeting.ai_follow_up = parsed.get("follow_up", "")
    db.commit()
    db.refresh(meeting)

    return {"meeting": meeting.to_dict(), **_meta(result)}


# ---------------------------------------------------------------- Goals / KPIs


async def ai_kpi_analysis(db, goal, requested_provider=None):
    progress = 0
    if goal.target:
        progress = round(min(100, max(0, (goal.current_value / goal.target) * 100)), 1)

    system_prompt = (
        "You are a business analyst inside OpsPilot AI reviewing a KPI/goal. Provide a "
        "concise markdown response with sections 'Performance Summary', 'Concerns', "
        "'Possible Causes', 'Recommendations', 'Next Steps'. Under 300 words."
    )
    user_prompt = (
        f"Goal: {goal.name}\n"
        f"Description: {goal.description or 'N/A'}\n"
        f"Target: {goal.target} {goal.unit}\n"
        f"Current value: {goal.current_value} {goal.unit}\n"
        f"Progress: {progress}%\n"
        f"Deadline: {goal.deadline or 'N/A'}\n"
        f"Owner: {goal.owner or 'N/A'}"
    )

    result = await ai_router.run_ai(db, "kpi_analysis", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=600)
    goal.ai_analysis = result["text"]
    db.commit()
    db.refresh(goal)
    return {"analysis": result["text"], **_meta(result), "goal": goal.to_dict()}


# ---------------------------------------------------------------- Risks


async def ai_risk_analysis(db, risk, requested_provider=None):
    score = (risk.probability or 0) * (risk.impact or 0)
    system_prompt = (
        "You are a risk management analyst inside OpsPilot AI. Analyze the risk and "
        "respond in markdown with sections 'Risk Level', 'Potential Consequences', "
        "'Mitigation Strategies', 'Recommended Actions'. Under 300 words."
    )
    user_prompt = (
        f"Risk: {risk.title}\n"
        f"Description: {risk.description or 'N/A'}\n"
        f"Probability (1-5): {risk.probability}\n"
        f"Impact (1-5): {risk.impact}\n"
        f"Risk score (probability x impact): {score}\n"
        f"Current status: {risk.status}\n"
        f"Existing mitigation plan: {risk.mitigation_plan or 'None yet'}"
    )

    result = await ai_router.run_ai(db, "risk_analysis", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=600)
    risk.ai_analysis = result["text"]
    db.commit()
    db.refresh(risk)
    return {"analysis": result["text"], **_meta(result), "risk": risk.to_dict()}


# ---------------------------------------------------------------- Ideas


async def ai_evaluate_idea(db, idea, requested_provider=None):
    system_prompt = (
        "You are a startup venture analyst inside OpsPilot AI. Score a business idea. "
        "Respond with ONLY a JSON object of exactly this shape: "
        '{"market_potential": <0-10>, "difficulty": <0-10>, "business_value": <0-10>, '
        '"risk": <0-10>, "innovation": <0-10>, "overall_score": <0-10>, '
        '"evaluation": "<2-4 sentence explanation>"}'
    )
    user_prompt = (
        f"Idea: {idea.title}\n"
        f"Description: {idea.description or 'N/A'}\n"
        f"Target customer: {idea.target_customer or 'N/A'}\n"
        f"Expected value: {idea.expected_value or 'N/A'}\n"
        f"Estimated difficulty (self-reported): {idea.estimated_difficulty}"
    )

    result = await ai_router.run_ai(db, "idea_evaluation", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=500)
    parsed = ai_router.extract_json(result["text"]) or {}

    def num(key):
        try:
            return float(parsed.get(key))
        except (TypeError, ValueError):
            return None

    idea.ai_market_potential = num("market_potential")
    idea.ai_difficulty_score = num("difficulty")
    idea.ai_business_value = num("business_value")
    idea.ai_risk_score = num("risk")
    idea.ai_innovation_score = num("innovation")
    idea.ai_overall_score = num("overall_score")
    idea.ai_evaluation_text = parsed.get("evaluation", "") or result["text"]
    db.commit()
    db.refresh(idea)

    return {"idea": idea.to_dict(), **_meta(result)}


# ---------------------------------------------------------------- Assistant


async def ai_assistant(db, question: str, context: dict, requested_provider=None):
    system_prompt = (
        "You are the OpsPilot AI Operations Assistant, embedded in a real startup "
        "operations platform. Answer the user's question using ONLY the application "
        "data provided below - reference specific tasks, projects, risks, or goals by "
        "name where relevant. Be concise, practical, and actionable. Respond in markdown. "
        "If the data doesn't contain enough information to answer confidently, say so."
    )
    user_prompt = (
        f"Application data snapshot (JSON):\n{json.dumps(context, default=str)[:6000]}\n\n"
        f"User question: {question}"
    )

    result = await ai_router.run_ai(db, "assistant", system_prompt, user_prompt,
                                     requested_provider=requested_provider, max_tokens=700)
    return {"answer": result["text"], **_meta(result)}


def _meta(result):
    return {
        "provider": result["provider"],
        "provider_label": result["provider_label"],
        "fallback_used": result["fallback_used"],
        "original_provider": result["original_provider"],
        "original_provider_label": result.get("original_provider_label"),
    }
