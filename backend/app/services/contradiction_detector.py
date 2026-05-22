from __future__ import annotations
import json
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


class ContradictionDetector:
    """Detect contradictions across documents using GPT-4.1 Mini."""

    @staticmethod
    async def detect_contradictions(claims: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Detect contradictions between claims from different documents."""
        if len(claims) < 2:
            return []

        claims_json = json.dumps(claims, indent=2, default=str)
        prompt = f"""Analyze these claims from documents for contradictions:
{claims_json}

Return a JSON array of contradictions:
[
  {{
    "claim_a": "claim text",
    "claim_a_source": "document ID",
    "claim_b": "claim text",
    "claim_b_source": "document ID",
    "contradiction_type": "factual | date | ownership | value | identity",
    "explanation": "why these contradict",
    "confidence": 0.0 to 1.0,
    "severity": "low | medium | high"
  }}
]

Return ONLY valid JSON array, no markdown."""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=3000,
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception:
            return []

    @staticmethod
    async def analyze_claim_pair(claim_a: str, claim_b: str, context: str = "") -> dict[str, Any]:
        """Detailed analysis of two potentially contradictory claims."""
        prompt = f"""Analyze if these two claims contradict each other:

Claim A: {claim_a}
Claim B: {claim_b}

Additional context: {context}

Return a JSON object:
{{
  "is_contradiction": true | false,
  "contradiction_type": "string or null",
  "explanation": "detailed explanation",
  "confidence": 0.0 to 1.0,
  "possible_reconciliation": "explanation if not a true contradiction"
}}

Return ONLY valid JSON, no markdown."""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception:
            return {
                "is_contradiction": False,
                "contradiction_type": None,
                "explanation": "Analysis failed",
                "confidence": 0.0,
                "possible_reconciliation": None,
            }

    @staticmethod
    async def classify_contradiction_severity(
        contradiction_desc: str,
        affected_entities: list[str],
        case_sensitivity: str = "high",
    ) -> str:
        """Classify contradiction severity for investigation."""
        entities_str = ", ".join(affected_entities[:10])
        prompt = f"""Rate the severity of this contradiction for an investigation:

Contradiction: {contradiction_desc}
Affected entities: {entities_str}
Case sensitivity level: {case_sensitivity}

Return ONLY one word: critical, high, medium, or low"""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=10,
            )
            severity = response.choices[0].message.content.strip().lower()
            valid_severities = ["critical", "high", "medium", "low"]
            return severity if severity in valid_severities else "medium"
        except Exception:
            return "medium"

    @staticmethod
    async def generate_contradiction_report(contradictions: list[dict]) -> dict[str, Any]:
        """Generate summary report of contradictions."""
        if not contradictions:
            return {
                "total_contradictions": 0,
                "by_severity": {},
                "by_type": {},
                "summary": "No contradictions detected",
                "recommendations": [],
            }

        contradictions_json = json.dumps(contradictions[:50], indent=2, default=str)
        prompt = f"""Summarize these contradictions into a report:
{contradictions_json}

Return a JSON object:
{{
  "total_contradictions": number,
  "by_severity": {{"critical": count, "high": count, "medium": count, "low": count}},
  "by_type": {{"factual": count, "date": count, ...}},
  "pattern_summary": "identified patterns",
  "recommendations": ["action1", "action2"],
  "requires_manual_review": boolean
}}

Return ONLY valid JSON, no markdown."""

        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=1000,
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception:
            return {
                "total_contradictions": len(contradictions),
                "by_severity": {},
                "by_type": {},
                "summary": "Report generation pending",
                "recommendations": [],
                "requires_manual_review": True,
            }
