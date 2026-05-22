from __future__ import annotations
import json
import asyncio
from typing import Any
from openai import AsyncOpenAI
from app.config import get_settings

settings = get_settings()
_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY or "sk-dummy")
    return _client


class DocumentAnalyzer:
    """Extract entities and classify documents using GPT-4.1 Mini."""

    @staticmethod
    async def extract_entities(text: str, doc_type: str = "unknown") -> dict[str, Any]:
        """Extract named entities from document text."""
        prompt = f"""Analyze the following document text and extract all named entities.
Return a JSON object with these entity types:
- persons: list of person names mentioned
- organizations: list of organization names
- dates: list of dates/times mentioned
- locations: list of locations
- amounts: list of financial amounts with currency
- legal_references: list of legal case citations

Document type: {doc_type}
Document text:
{text[:4000]}

Return ONLY valid JSON, no markdown or extra text."""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=1000,
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            return {
                "persons": [],
                "organizations": [],
                "dates": [],
                "locations": [],
                "amounts": [],
                "legal_references": [],
                "error": str(e),
            }

    @staticmethod
    async def classify_document(text: str, filename: str) -> str:
        """Classify document type: court_filing, financial_record, correspondence, etc."""
        prompt = f"""Classify this document into ONE of these types:
- court_filing
- financial_record
- correspondence
- leaked_doc
- public_record
- interview_transcript

Filename: {filename}
Document preview (first 500 chars):
{text[:500]}

Return ONLY the classification type as a single lowercase word, no explanation."""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=50,
            )
            classification = response.choices[0].message.content.strip().lower()
            valid_types = [
                "court_filing",
                "financial_record",
                "correspondence",
                "leaked_doc",
                "public_record",
                "interview_transcript",
            ]
            return classification if classification in valid_types else "public_record"
        except Exception:
            return "public_record"

    @staticmethod
    async def assess_relevance(text: str, case_keywords: list[str]) -> float:
        """Assess document relevance to case (0.0 to 1.0)."""
        if not case_keywords:
            return 0.5

        prompt = f"""Rate how relevant this document is to an investigation with these keywords:
Keywords: {', '.join(case_keywords)}

Document preview:
{text[:1000]}

Return ONLY a number between 0 and 1 (e.g., 0.85), no explanation."""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=20,
            )
            score_str = response.choices[0].message.content.strip()
            return float(score_str)
        except Exception:
            return 0.5
