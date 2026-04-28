"""
Generated CV schema.

Represents the structured output from the CareerStrategist agent.
"""

from pydantic import BaseModel, Field


class CVSection(BaseModel):
    """A single section of the generated CV."""

    title: str
    content: str


class CVSchema(BaseModel):
    """Structured CV output."""

    summary: str = ""
    sections: list[CVSection] = Field(default_factory=list)
    raw_text: str = ""  # Full CV as rendered markdown/text
