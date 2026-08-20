from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship

from database.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    status = Column(String(20), default="Todo")  # Todo, In Progress, Blocked, Completed
    priority = Column(String(20), default="Medium")  # Low, Medium, High, Critical
    due_date = Column(String(20), default="")
    tags = Column(Text, default="")  # comma-separated

    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    assignee_id = Column(Integer, ForeignKey("team_members.id"), nullable=True)

    ai_priority = Column(String(20), default="")
    ai_urgency = Column(Float, default=None, nullable=True)
    ai_effort_hours = Column(Float, default=None, nullable=True)
    ai_reason = Column(Text, default="")
    ai_recommendation_status = Column(String(20), default="none")  # none, pending, accepted, rejected

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="tasks")
    assignee = relationship("TeamMember", back_populates="tasks")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "priority": self.priority,
            "due_date": self.due_date,
            "tags": [t.strip() for t in (self.tags or "").split(",") if t.strip()],
            "project_id": self.project_id,
            "project_name": self.project.name if self.project else None,
            "assignee_id": self.assignee_id,
            "assignee_name": self.assignee.name if self.assignee else None,
            "ai_priority": self.ai_priority,
            "ai_urgency": self.ai_urgency,
            "ai_effort_hours": self.ai_effort_hours,
            "ai_reason": self.ai_reason,
            "ai_recommendation_status": self.ai_recommendation_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
