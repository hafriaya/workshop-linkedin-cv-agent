"""
LinkedIn profile data schema.

Field names match the Chrome extension's camelCase output exactly.
"""

from pydantic import BaseModel, Field


class ExperienceItem(BaseModel):
    """A single work experience entry from LinkedIn."""

    title: str = ""
    date: str = ""
    location: str = ""
    description: str = ""
    image: str = ""


class EducationItem(BaseModel):
    """A single education entry from LinkedIn."""

    title: str = ""
    degree: str = ""
    date: str = ""


class ProfileSchema(BaseModel):
    """
    Complete LinkedIn profile data as scraped by the Chrome extension.

    Field names use camelCase to match the extension's JSON payload.
    """

    name: str
    bio: str = ""
    about: str = ""
    profilePic: str = ""
    experience: list[ExperienceItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
