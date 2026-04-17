from pydantic import BaseModel, Field
from typing import List
from datetime import datetime, timezone
from enum import Enum
import uuid


class CampaignStatus(str, Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"


class Campaign(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    campaign_name: str
    target_industry: str
    target_country: str
    keywords: List[str] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: CampaignStatus = CampaignStatus.ACTIVE
