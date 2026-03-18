from typing import Literal
from pydantic import BaseModel, Field
from .enums import SSEEventType
from .findings import Finding

class ToolsStartEvent(BaseModel):
    type: Literal[SSEEventType.TOOLS_START] = SSEEventType.TOOLS_START

class ToolsCompleteEvent(BaseModel):
    type: Literal[SSEEventType.TOOLS_COMPLETE] = SSEEventType.TOOLS_COMPLETE
    finding_count: int = Field(ge=0)
    error_count: int = Field(ge=0)

class FindingEvent(BaseModel):
    type: Literal[SSEEventType.FINDING] = SSEEventType.FINDING
    finding: Finding

class AgentStartEvent(BaseModel):
    type: Literal[SSEEventType.AGENT_START] = SSEEventType.AGENT_START
    agent: str

class AgentCompleteEvent(BaseModel):
    type: Literal[SSEEventType.AGENT_COMPLETE] = SSEEventType.AGENT_COMPLETE
    agent: str
    finding_count: int = Field(ge=0)
    error: str | None = None  # set when this reviewer failed

class SummaryEvent(BaseModel):
    type: Literal[SSEEventType.SUMMARY] = SSEEventType.SUMMARY
    summary: str
    score: int = Field(ge=0, le=100)

class ReportIssue(BaseModel):
    title: str
    category: str
    severity: str
    line_start: int | None = None
    suggestion: str
    fixed_code: str | None = None
    source_indices: list[int]  # references into the findings list

class ReportEvent(BaseModel):
    type: Literal[SSEEventType.REPORT] = SSEEventType.REPORT
    issues: list[ReportIssue]
    coverage: float  # % of original findings covered (should be 100%)

class ErrorEvent(BaseModel):
    type: Literal[SSEEventType.ERROR] = SSEEventType.ERROR
    error: str
    detail: str | None = None

class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
    status_code: int = Field(ge=400, le=599)
