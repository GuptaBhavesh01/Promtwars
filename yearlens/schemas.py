from typing import Literal
from pydantic import BaseModel, Field


class Insight(BaseModel):
    title: str = Field(description="Short, specific insight title")
    explanation: str
    category: Literal[
        "recurring_theme",
        "important_event",
        "workload_change",
        "positive_period",
        "turning_point",
        "blind_spot",
    ]
    evidence_ids: list[str] = Field(
        description="IDs of supplied records supporting this finding"
    )
    confidence: Literal["low", "moderate", "high"]
    uncertainty: str = Field(
        description="Limitations, alternative explanations, or why evidence is thin"
    )


class ReflectionReport(BaseModel):
    overview: str
    themes: list[Insight]
    important_events: list[Insight]
    workload_patterns: list[Insight]
    positive_periods: list[Insight]
    potential_turning_points: list[Insight]
    blind_spots: list[Insight]
    limitations: list[str]