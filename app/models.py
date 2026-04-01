import datetime
from typing import List, Literal, Union

from pydantic import BaseModel


class MedicalEvent(BaseModel):
    event_type: Literal["diagnosis", "treatment", "procedure", "medication"]
    description: str
    date: Union[datetime.date, None] = None
    provider: Union[str, None] = None
    source_section: str
    confidence: float


class CoverageResult(BaseModel):
    event: MedicalEvent
    is_covered: bool
    matched_policy_item: Union[str, None] = None


class TriageResponse(BaseModel):
    timeline: List[CoverageResult]
    summary: str
    flags: List[str]


class TriageRequest(BaseModel):
    text: str
