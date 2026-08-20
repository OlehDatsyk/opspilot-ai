from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime

from database.database import Base


class Risk(Base):
    __tablename__ = "risks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    probability = Column(Integer, default=3)  # 1-5
    impact = Column(Integer, default=3)  # 1-5
    status = Column(String(20), default="Open")  # Open, Mitigated, Closed
    owner = Column(String(150), default="")
    mitigation_plan = Column(Text, default="")

    ai_analysis = Column(Text, default="")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        score = (self.probability or 0) * (self.impact or 0)
        if score >= 17:
            level = "Critical"
        elif score >= 10:
            level = "High"
        elif score >= 5:
            level = "Medium"
        else:
            level = "Low"
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "probability": self.probability,
            "impact": self.impact,
            "risk_score": score,
            "risk_level": level,
            "status": self.status,
            "owner": self.owner,
            "mitigation_plan": self.mitigation_plan,
            "ai_analysis": self.ai_analysis,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
