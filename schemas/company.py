from pydantic import BaseModel
from typing import Optional


class Company(BaseModel):
    name: str
    website: str
    country: str
    industry: str
    domain_authority: Optional[int] = None
    backlinks: Optional[int] = None
    description: Optional[str] = None
    contact_email: Optional[str] = None
