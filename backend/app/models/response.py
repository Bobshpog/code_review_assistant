from pydantic import BaseModel
from .findings import Finding

class ReviewSummary(BaseModel):
    summary: str
    findings: list[Finding]
