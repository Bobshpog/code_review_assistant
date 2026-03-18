from pydantic import BaseModel, Field
from .enums import Category, Severity, Source

class LineRange(BaseModel):
    start: int = Field(ge=1)
    end: int = Field(ge=1)

class Finding(BaseModel):
    category: Category
    severity: Severity
    source: Source
    title: str = Field(max_length=200)
    description: str = Field(max_length=2000)
    line_range: LineRange | None = None
    suggestion: str = Field(max_length=2000)
    fixed_code: str | None = None

class CodeMetrics(BaseModel):
    lines_of_code: int = Field(ge=0)
    num_functions: int = Field(ge=0)
    avg_cyclomatic_complexity: float = Field(ge=0)
    max_cyclomatic_complexity: float = Field(ge=0)
    maintainability_index: float | None = Field(default=None, ge=0, le=100)
