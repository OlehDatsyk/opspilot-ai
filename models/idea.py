from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Text, DateTime, Float

from database.database import Base


class Idea(Base):
    __tablename__ = "ideas"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text, default="")
    target_customer = Column(String(300), default="")
    expected_value = Column(String(300), default="")
    estimated_difficulty = Column(String(20), default="Medium")  # Low, Medium, High

    ai_market_potential = Column(Float, nullable=True)
    ai_difficulty_score = Column(Float, nullable=True)
    ai_business_value = Column(Float, nullable=True)
    ai_risk_score = Column(Float, nullable=True)
    ai_innovation_score = Column(Float, nullable=True)
    ai_overall_score = Column(Float, nullable=True)
    ai_evaluation_text = Column(Text, default="")

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "target_customer": self.target_customer,
            "expected_value": self.expected_value,
            "estimated_difficulty": self.estimated_difficulty,
            "ai_market_potential": self.ai_market_potential,
            "ai_difficulty_score": self.ai_difficulty_score,
            "ai_business_value": self.ai_business_value,
            "ai_risk_score": self.ai_risk_score,
            "ai_innovation_score": self.ai_innovation_score,
            "ai_overall_score": self.ai_overall_score,
            "ai_evaluation_text": self.ai_evaluation_text,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
