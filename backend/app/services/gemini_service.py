import logging

from google import genai

from app.core.config import settings

logger = logging.getLogger(__name__)


def explain_findings(
    question: str,
    evidence: dict,
    previous_context: list[dict] | None = None,
) -> str | None:
    """Explain calculated evidence. Gemini is never the source of metrics."""
    if not settings.GEMINI_API_KEY:
        return None

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        prompt = f"""
You are the business analyst assistant inside InsightFlow AI.

User question:
{question}

Verified calculations produced by Python/Pandas (treat as the only source of facts):
{evidence}

Previous conversation context:
{previous_context or []}

Rules:
- Explain only facts explicitly present in the verified calculations.
- Never invent numbers, causes, columns, filters, dates, or business events.
- Distinguish correlation/observed differences from proven causation.
- If the evidence says a comparison is unavailable, say so clearly.
- Give a concise business interpretation, then practical next checks.
- Do not claim you inspected data that is not represented in the evidence.
"""
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
        )
        return (response.text or "").strip() or None
    except Exception:
        logger.exception("Gemini explanation failed")
        return None
