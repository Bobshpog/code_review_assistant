from pydantic import BaseModel, Field
from .findings import Finding

class ReviewSummary(BaseModel):
    summary: str
    score: int = Field(ge=0, le=100)
    findings: list[Finding]
