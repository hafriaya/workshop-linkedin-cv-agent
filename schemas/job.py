"""
Job description schema.

Field names match the Chrome extension's job scraping output.
"""

from pydantic import BaseModel


class JobSchema(BaseModel):
    """Job data as scraped from a LinkedIn job listing."""

    title: str = ""
    company: str = ""
    location: str = ""
    description: str = ""
    employment_type: str = ""
    seniority_level: str = ""
    # ISO 639-1 language code detected from the offer text by the
    # extension (e.g. "fr", "en", "es", "de", "ar"). When non-empty
    # the CV is generated in this language to match the offer.
    language: str = ""
    url: str = ""
