"""
CV Scoring tool.

ADK-compatible function tool for the RecruiterReviewer agent.
Produces a structured evaluation with granular score breakdown.
"""


def score_cv(
    relevance: int,
    impact: int,
    structure: int,
    keywords: int,
    strengths: str,
    improvements: str,
    overall_feedback: str,
) -> dict:
    """
    Score and review a CV with a detailed breakdown.
    Call this tool to provide your structured evaluation of the CV.

    Args:
        relevance: Score from 0 to 100 measuring how well the CV aligns
            with the target job requirements or general market expectations.
        impact: Score from 0 to 100 measuring the quality of achievement-oriented
            language, quantified results, and demonstrated business value.
        structure: Score from 0 to 100 measuring layout quality, readability,
            professional formatting, and logical section ordering.
        keywords: Score from 0 to 100 measuring ATS keyword coverage, use of
            industry-standard terminology, and relevant technical terms.
        strengths: Comma-separated list of specific CV strengths.
            Example: "Strong quantified achievements, Clear career progression,
            Excellent technical skills coverage".
        improvements: Comma-separated list of specific improvements needed.
            Example: "Add more metrics to recent role, Include leadership examples,
            Expand skills section with certifications".
        overall_feedback: A 2-3 sentence summary providing constructive
            overall assessment of the CV quality and key recommendations.

    Returns:
        Complete review with overall score, breakdown, and actionable feedback.
    """
    # Clamp scores to valid range
    scores = {
        "relevance": max(0, min(100, relevance)),
        "impact": max(0, min(100, impact)),
        "structure": max(0, min(100, structure)),
        "keywords": max(0, min(100, keywords)),
    }

    overall = round(sum(scores.values()) / len(scores))

    return {
        "status": "success",
        "review": {
            "score": overall,
            "breakdown": scores,
            "strengths": [s.strip() for s in strengths.split(",") if s.strip()],
            "improvements": [i.strip() for i in improvements.split(",") if i.strip()],
            "feedback": overall_feedback.strip(),
        },
    }
