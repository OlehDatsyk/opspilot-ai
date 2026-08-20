from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime

from database.database import Base


class AutomationLog(Base):
    __tablename__ = "automation_logs"

    id = Column(Integer, primary_key=True, index=True)
    automation_name = Column(String(150), nullable=False)
    trigger = Column(String(200), default="")
    status = Column(String(20), default="Running")  # Success, Failed, Running
    result = Column(Text, default="")
    ai_provider_used = Column(String(50), default="")
    started_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    finished_at = Column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "automation_name": self.automation_name,
            "trigger": self.trigger,
            "status": self.status,
            "result": self.result,
            "ai_provider_used": self.ai_provider_used,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
        }
