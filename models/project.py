from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime, Table, ForeignKey
from sqlalchemy.orm import relationship

from database.database import Base

project_team_association = Table(
    "project_team",
    Base.metadata,
    Column("project_id", Integer, ForeignKey("projects.id"), primary_key=True),
    Column("team_member_id", Integer, ForeignKey("team_members.id"), primary_key=True),
)


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, default="")
    start_date = Column(String(20), default="")
    deadline = Column(String(20), default="")
    status = Column(String(20), default="Planning")  # Planning, Active, On Hold, Completed
    goals = Column(Text, default="")
    ai_review = Column(Text, default="")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    tasks = relationship("Task", back_populates="project")
    team_members = relationship("TeamMember", secondary=project_team_association, backref="projects")

    def to_dict(self):
        total = len(self.tasks)
        completed = len([t for t in self.tasks if t.status == "Completed"])
        progress = round((completed / total) * 100, 1) if total else 0
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "start_date": self.start_date,
            "deadline": self.deadline,
            "status": self.status,
            "goals": self.goals,
            "ai_review": self.ai_review,
            "team_members": [m.id for m in self.team_members],
            "team_member_names": [m.name for m in self.team_members],
            "tasks_total": total,
            "tasks_completed": completed,
            "tasks_remaining": total - completed,
            "progress": progress,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
