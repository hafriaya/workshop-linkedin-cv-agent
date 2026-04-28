"""
Prompt builder utilities.

Used by the service layer to construct the user message sent to the agent pipeline.
These are NOT agent tools — they run in the service layer before agent invocation.
"""

import json
from typing import Any


# ISO-639-1 → human-readable name mapping. Anything outside this map
# is passed through verbatim (the agent model recognises virtually
# any well-formed language name).
_LANG_NAMES = {
    "fr": "French",
    "en": "English",
    "es": "Spanish",
    "de": "German",
    "it": "Italian",
    "pt": "Portuguese",
    "ar": "Arabic",
    "nl": "Dutch",
    "ru": "Russian",
    "zh": "Chinese",
    "ja": "Japanese",
    "ko": "Korean",
}


def _language_name(code: str) -> str:
    """Map an ISO-639-1 language code to a human-readable name."""
    if not code:
        return ""
    return _LANG_NAMES.get(code.lower().strip(), code)


def build_cv_context(profile_json: str, job_json: str = "") -> str:
    """
    Build the context message combining profile and job data for CV generation.

    Args:
        profile_json: JSON string of the user's profile data.
        job_json: Optional JSON string of the target job description.

    Returns:
        Formatted context string to send as the user message to the pipeline.
    """
    # Detect the language hint embedded in the job JSON (if any). The
    # extension passes ISO codes via `JobSchema.language`.
    language_name = ""
    if job_json and job_json.strip():
        try:
            parsed = json.loads(job_json)
            language_name = _language_name(parsed.get("language", ""))
        except Exception:
            pass

    lines = [
        "# CV Generation Request",
        "",
        "## USER PROFILE DATA",
        "```json",
        profile_json,
        "```",
        "",
    ]

    if job_json and job_json.strip():
        lines.extend([
            "## TARGET JOB DESCRIPTION",
            "```json",
            job_json,
            "```",
            "",
            "Please generate a CV tailored to this specific job. "
            "Align the professional summary and emphasize relevant experience.",
        ])
    else:
        lines.extend([
            "## NOTE",
            "No specific job target provided. Generate a well-rounded, "
            "general-purpose professional CV that highlights the candidate's "
            "strongest achievements and broadest skill set.",
        ])

    if language_name:
        lines.extend([
            "",
            "## OUTPUT LANGUAGE (STRICT)",
            f"Write the ENTIRE CV in **{language_name}** to match the language of "
            f"the job offer. This includes section titles (e.g. "
            f"\"Professional Summary\", \"Work Experience\", \"Education\", "
            f"\"Skills\", \"Projects\"), bullet points, dates wording, and any "
            f"narrative prose. Proper nouns (company names, technologies, "
            f"institution names) MUST be kept in their original form. "
            f"Do NOT mix languages — every translatable phrase must be in "
            f"{language_name}.",
        ])

    return "\n".join(lines)


def build_improvement_context(
    previous_score: int,
    feedback: str,
    improvements: list[str],
    original_context: str,
) -> str:
    """
    Build context for a retry iteration incorporating reviewer feedback.

    Args:
        previous_score: Score from the previous attempt.
        feedback: Overall feedback from the reviewer.
        improvements: List of specific improvements needed.
        original_context: The original profile + job context.

    Returns:
        Enhanced context message with improvement instructions prepended.
    """
    improvement_list = "\n".join(f"  - {imp}" for imp in improvements)

    return (
        f"# IMPROVEMENT REQUEST (Previous Score: {previous_score}/100)\n\n"
        f"The previous CV was reviewed and scored {previous_score}/100.\n\n"
        f"## Reviewer Feedback\n{feedback}\n\n"
        f"## Required Improvements\n{improvement_list}\n\n"
        f"Please generate an IMPROVED CV addressing ALL the feedback above.\n\n"
        f"---\n\n"
        f"{original_context}"
    )
