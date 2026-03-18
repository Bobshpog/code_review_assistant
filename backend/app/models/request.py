from pydantic import BaseModel, Field
from .enums import Language

class ReviewRequest(BaseModel):
    code: str = Field(min_length=1, max_length=50_000)
    language: Language
