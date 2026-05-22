"""Timeline event extraction. Migrated to async OpenAI v1 SDK; the v0
`openai.ChatCompletion.create` path used previously was removed in openai>=1.0."""
from __future__ import annotations
import json
from datetime import date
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


class TimelineBuilder:
    """Extract and reconstruct timelines from documents using GPT-4.1 Mini."""

    @staticmethod
    async def extract_events(text: str) -> list[dict[str, Any]]:
        prompt = f"""Extract timestamped events from this document.
Return JSON: {{ "events": [{{ "date":"YYYY-MM-DD or null", "description":"...", "entities_mentioned":["..."], "confidence":0.0-1.0, "quote":"..." }}] }}

Document:
{text[:4000]}

Return ONLY JSON, no markdown."""
        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            payload = json.loads(content)
            events = payload.get("events", []) if isinstance(payload, dict) else []
            return [e for e in events if isinstance(e, dict)]
        except Exception:
            return []

    @staticmethod
    async def normalize_dates(date_strings: list[str]) -> dict[str, date | None]:
        if not date_strings:
            return {}
        prompt = f"""Normalize each date string to ISO 8601 (YYYY-MM-DD) or null.
Input: {json.dumps(date_strings)}
Return: {{ "normalized": {{ "input1":"YYYY-MM-DD or null", ... }} }}.
Return ONLY JSON."""
        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=1000,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            payload = json.loads(content)
            return payload.get("normalized", {}) if isinstance(payload, dict) else {d: None for d in date_strings}
        except Exception:
            return {d: None for d in date_strings}

    @staticmethod
    async def detect_inconsistencies(events: list[dict]) -> list[dict[str, Any]]:
        if len(events) < 2:
            return []
        prompt = f"""Find temporal inconsistencies in these events.
Events:
{json.dumps(events, indent=2, default=str)}

Return JSON: {{ "inconsistencies": [{{ "event_a":"...", "event_b":"...", "inconsistency_type":"sequence|date_gap|duration_impossible|causality", "explanation":"...", "severity":"low|medium|high" }}] }}.
Return ONLY JSON."""
        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            payload = json.loads(content)
            return payload.get("inconsistencies", []) if isinstance(payload, dict) else []
        except Exception:
            return []

    @staticmethod
    async def flag_timeline_gaps(events: list[dict], significance_threshold: str = "high") -> list[dict[str, Any]]:
        if len(events) < 2:
            return []
        prompt = f"""Identify significant gaps in this timeline.
Events:
{json.dumps(events, indent=2, default=str)}

Significance threshold: {significance_threshold}.
Return JSON: {{ "gaps": [{{ "gap_period":"YYYY-MM-DD to YYYY-MM-DD", "preceding_event":"...", "following_event":"...", "gap_duration_days": N, "significance":"..." }}] }}.
Return ONLY JSON."""
        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=1500,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            payload = json.loads(content)
            return payload.get("gaps", []) if isinstance(payload, dict) else []
        except Exception:
            return []
