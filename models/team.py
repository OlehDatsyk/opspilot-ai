from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.orm import relationship

from database.database import Base


class TeamMember(Base):
    __tablename__ = "team_members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    role = Column(String(150), default="")
    email = Column(String(200), default="")
    skills = Column(Text, default="")  # comma-separated
    workload = Column(Integer, default=0)  # 0-100 percent current workload
    status = Column(String(20), default="Active")  # Active, Away, Inactive
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    tasks = relationship("Task", back_populates="assignee")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "email": self.email,
            "skills": [s.strip() for s in (self.skills or "").split(",") if s.strip()],
            "workload": self.workload,
            "status": self.status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
