from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime

from database.database import Base


class Meeting(Base):
    __tablename__ = "meetings"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    date = Column(String(20), default="")
    time = Column(String(20), default="")
    participants = Column(Text, default="")  # comma-separated names
    agenda = Column(Text, default="")
    notes = Column(Text, default="")

    ai_summary = Column(Text, default="")
    ai_decisions = Column(Text, default="")
    ai_action_items = Column(Text, default="")  # JSON string list
    ai_follow_up = Column(Text, default="")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        import json
        try:
            action_items = json.loads(self.ai_action_items) if self.ai_action_items else []
        except Exception:
            action_items = []
        return {
            "id": self.id,
            "title": self.title,
            "date": self.date,
            "time": self.time,
            "participants": [p.strip() for p in (self.participants or "").split(",") if p.strip()],
            "agenda": self.agenda,
            "notes": self.notes,
            "ai_summary": self.ai_summary,
            "ai_decisions": self.ai_decisions,
            "ai_action_items": action_items,
            "ai_follow_up": self.ai_follow_up,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
