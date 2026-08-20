from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Float

from database.database import Base


class AILog(Base):
    __tablename__ = "ai_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    provider = Column(String(50), default="")
    operation = Column(String(100), default="")
    success = Column(Boolean, default=False)
    response_time_ms = Column(Float, default=0)
    error_type = Column(String(100), default="")
    fallback_used = Column(Boolean, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "provider": self.provider,
            "operation": self.operation,
            "success": self.success,
            "response_time_ms": self.response_time_ms,
            "error_type": self.error_type,
            "fallback_used": self.fallback_used,
        }
