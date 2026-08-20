"""Pydantic request/response schemas for OpsPilot AI's API."""
from typing import Optional, List
from pydantic import BaseModel, Field


# ---------------------------------------------------------------- Tasks
class TaskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = ""
    status: Optional[str] = "Todo"
    priority: Optional[str] = "Medium"
    due_date: Optional[str] = ""
    tags: Optional[str] = ""
    project_id: Optional[int] = None
    assignee_id: Optional[int] = None


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    due_date: Optional[str] = None
    tags: Optional[str] = None
    project_id: Optional[int] = None
    assignee_id: Optional[int] = None


# ---------------------------------------------------------------- Projects
class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = ""
    start_date: Optional[str] = ""
    deadline: Optional[str] = ""
    status: Optional[str] = "Planning"
    goals: Optional[str] = ""
    team_member_ids: Optional[List[int]] = []


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[str] = None
    deadline: Optional[str] = None
    status: Optional[str] = None
    goals: Optional[str] = None
    team_member_ids: Optional[List[int]] = None


# ---------------------------------------------------------------- Team
class TeamMemberCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    role: Optional[str] = ""
    email: Optional[str] = ""
    skills: Optional[str] = ""
    workload: Optional[int] = 0
    status: Optional[str] = "Active"


class TeamMemberUpdate(BaseModel):
    name: Optional[str] = None
    role: Optional[str] = None
    email: Optional[str] = None
    skills: Optional[str] = None
    workload: Optional[int] = None
    status: Optional[str] = None


# ---------------------------------------------------------------- Meetings
class MeetingCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    date: Optional[str] = ""
    time: Optional[str] = ""
    participants: Optional[str] = ""
    agenda: Optional[str] = ""
    notes: Optional[str] = ""


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    date: Optional[str] = None
    time: Optional[str] = None
    participants: Optional[str] = None
    agenda: Optional[str] = None
    notes: Optional[str] = None


# ---------------------------------------------------------------- Goals
class GoalCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = ""
    target: Optional[float] = 0
    current_value: Optional[float] = 0
    unit: Optional[str] = ""
    deadline: Optional[str] = ""
    owner: Optional[str] = ""


class GoalUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    target: Optional[float] = None
    current_value: Optional[float] = None
    unit: Optional[str] = None
    deadline: Optional[str] = None
    owner: Optional[str] = None


# ---------------------------------------------------------------- Risks
class RiskCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = ""
    probability: Optional[int] = Field(3, ge=1, le=5)
    impact: Optional[int] = Field(3, ge=1, le=5)
    status: Optional[str] = "Open"
    owner: Optional[str] = ""
    mitigation_plan: Optional[str] = ""


class RiskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    probability: Optional[int] = Field(None, ge=1, le=5)
    impact: Optional[int] = Field(None, ge=1, le=5)
    status: Optional[str] = None
    owner: Optional[str] = None
    mitigation_plan: Optional[str] = None


# ---------------------------------------------------------------- Ideas
class IdeaCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=300)
    description: Optional[str] = ""
    target_customer: Optional[str] = ""
    expected_value: Optional[str] = ""
    estimated_difficulty: Optional[str] = "Medium"


class IdeaUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    target_customer: Optional[str] = None
    expected_value: Optional[str] = None
    estimated_difficulty: Optional[str] = None


# ---------------------------------------------------------------- AI
class AIProviderRequest(BaseModel):
    provider: Optional[str] = "automatic"  # automatic | openai | claude | gemini


class TaskPrioritizeRequest(AIProviderRequest):
    task_id: int


class TaskRecommendationDecision(BaseModel):
    accept: bool


class ProjectReviewRequest(AIProviderRequest):
    project_id: int


class WorkloadAnalysisRequest(AIProviderRequest):
    pass


class MeetingAnalysisRequest(AIProviderRequest):
    meeting_id: int


class KPIAnalysisRequest(AIProviderRequest):
    goal_id: int


class RiskAnalysisRequest(AIProviderRequest):
    risk_id: int


class IdeaEvaluationRequest(AIProviderRequest):
    idea_id: int


class AssistantRequest(AIProviderRequest):
    question: str = Field(..., min_length=1)


class GenericAnalyzeRequest(AIProviderRequest):
    prompt: str = Field(..., min_length=1)


# ---------------------------------------------------------------- Automation
class AutomationRunRequest(BaseModel):
    name: Optional[str] = None  # None = run all scheduled automations
    provider: Optional[str] = "automatic"


# ---------------------------------------------------------------- Settings
class SettingsUpdate(BaseModel):
    app_name: Optional[str] = None
    default_ai_provider: Optional[str] = None
    auto_fallback: Optional[bool] = None
