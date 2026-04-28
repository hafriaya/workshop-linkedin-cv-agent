"""
CV Formatter tool.

ADK-compatible function tool that structures CV content into a clean document.
The LLM calls this tool to produce its final structured output.
"""


def format_cv(
    summary: str,
    experience_section: str,
    education_section: str,
    skills_section: str,
    projects_section: str = "",
) -> dict:
    """
    Format CV content into a structured professional document.
    Call this tool to output the final CV after crafting all sections.

    Args:
        summary: Professional summary paragraph (3-4 sentences capturing
            the candidate's core value proposition).
        experience_section: Work experience entries in reverse chronological
            order. Each entry should include job title, company, dates,
            and achievement-focused bullet points.
        education_section: Education entries with institution name, degree,
            field of study, and graduation dates.
        skills_section: Skills organized by category. Example format:
            Technical: Python, FastAPI, Docker | Soft: Leadership, Communication
            | Languages: English, French.
        projects_section: Optional section for relevant projects with brief
            descriptions and technologies used.

    Returns:
        Structured CV data with all sections assembled and full text rendering.
    """
    sections = [
        {"title": "Professional Summary", "content": summary},
        {"title": "Work Experience", "content": experience_section},
        {"title": "Education", "content": education_section},
        {"title": "Skills", "content": skills_section},
    ]

    if projects_section and projects_section.strip():
        sections.append({"title": "Projects", "content": projects_section})

    # Render full CV as clean markdown text
    full_text = "\n\n".join(
        f"## {section['title']}\n\n{section['content']}" for section in sections
    )

    return {
        "status": "success",
        "cv": {
            "summary": summary,
            "sections": sections,
            "raw_text": full_text,
        },
    }
