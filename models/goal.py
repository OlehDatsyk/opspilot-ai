from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime, Float

from database.database import Base


class Goal(Base):
    __tablename__ = "goals"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(300), nullable=False)
    description = Column(Text, default="")
    target = Column(Float, default=0)
    current_value = Column(Float, default=0)
    unit = Column(String(50), default="")
    deadline = Column(String(20), default="")
    owner = Column(String(150), default="")

    ai_analysis = Column(Text, default="")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        progress = 0
        if self.target and self.target != 0:
            progress = round(min(100, max(0, (self.current_value / self.target) * 100)), 1)
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "target": self.target,
            "current_value": self.current_value,
            "unit": self.unit,
            "deadline": self.deadline,
            "owner": self.owner,
            "progress": progress,
            "ai_analysis": self.ai_analysis,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
