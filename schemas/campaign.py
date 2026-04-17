from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
import uuid


class Campaign(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_name: str
    target_industry: str
    target_country: str
    keywords: List[str] = []
    created_at: datetime = Field(default_factory=datetime.utcnow)
    status: str = "active"
