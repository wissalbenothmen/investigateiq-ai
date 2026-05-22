"""Phase B — source-interview transcript ↔ case-document cross-validation.

Per the PDF spec for project_23:
    "Entity extraction and cross-document relationship analysis;
     natural language document querying; story lead generation with evidence
     confidence scoring."

This service:
- Reads the source-interview transcript
- Extracts named-entity-ish tokens (Persons, Orgs, Places, Money, Dates)
- Cross-checks each entity against every InvestigativeDocument's OCR text
  in the same case
- Returns:
    corroborations  — entities the transcript mentions AND >=1 doc mentions
    uncorroborated  — entities only the transcript mentions
    story_leads     — high-confidence findings (verbatim transcript + doc quote)

Falls back to a deterministic regex-based extractor when no GPT key is set
or when MOCK_FRAUD_GPT is on.
"""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional, Tuple

import openai

from app.config import get_settings


# --- Deterministic entity extractors (rule-based) -----------------------------

_PERSON_RE = re.compile(r"\b([A-Z][a-z]+\s+[A-Z][a-z]+)\b")  # Two-word capitalised
_ORG_RE = re.compile(
    r"\b([A-Z][A-Za-z0-9&'\.-]+(?:\s+(?:Inc|Ltd|LLC|Corp|Group|Holdings|Bank|Capital|Partners|Foundation|Authority|Agency|Committee|Senate|Ministry|Department|Cayman|Trust|Fund)))\b"
)
_MONEY_RE = re.compile(r"\$\s?[\d,]+(?:\.\d+)?(?:\s*(?:k|m|b|million|billion|thousand))?\b", re.IGNORECASE)
_DATE_RE = re.compile(
    r"\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s*\d{2,4}|"
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s*\d{4}|"
    r"\b\d{4}-\d{2}-\d{2}\b|"
    r"\b(?:late|early|mid)\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|January|February|March|April|May|June|July|August|September|October|November|December)\b",
    re.IGNORECASE,
)
_GEO_RE = re.compile(r"\b(Cayman|Switzerland|Delaware|Luxembourg|Panama|British Virgin Islands|BVI|Singapore|London|New York|Geneva|Zurich)\b")


def extract_entities(text: str) -> Dict[str, List[str]]:
    """Best-effort regex entity extraction. Returns dedup'd lists per category."""
    if not text:
        return {"persons": [], "organizations": [], "money": [], "dates": [], "places": []}
    persons = list({m.group(1) for m in _PERSON_RE.finditer(text)})
    orgs = list({m.group(1) for m in _ORG_RE.finditer(text)})
    money = list({m.group(0) for m in _MONEY_RE.finditer(text)})
    dates = list({m.group(0) for m in _DATE_RE.finditer(text)})
    places = list({m.group(1) for m in _GEO_RE.finditer(text)})
    return {
        "persons": sorted(persons),
        "organizations": sorted(orgs),
        "money": sorted(money),
        "dates": sorted(dates),
        "places": sorted(places),
    }


def _entity_snippets(text: str, entity: str, window: int = 60) -> List[str]:
    """Return verbatim context windows where the entity appears."""
    if not text or not entity:
        return []
    out: list[str] = []
    pat = re.compile(re.escape(entity), re.IGNORECASE)
    for m in pat.finditer(text):
        start = max(0, m.start() - window)
        end = min(len(text), m.end() + window)
        span = text[start:end].strip()
        if span and span not in out:
            out.append(span)
    return out[:3]


def _confidence(entity_type: str, transcript_hits: int, doc_hits: int) -> float:
    """Toy confidence scorer: 0 → 1.0 based on hit ratios + entity type."""
    base = min(1.0, 0.3 + 0.15 * transcript_hits + 0.2 * doc_hits)
    bumps = {"money": 0.1, "dates": 0.05, "places": 0.05}
    return round(min(1.0, base + bumps.get(entity_type, 0)), 2)


class SourceCorroborationAnalyzer:
    def __init__(self) -> None:
        settings = get_settings()
        self.mock_mode = (
            os.environ.get("MOCK_FRAUD_GPT", "").lower() in {"1", "true", "yes"}
            or not getattr(settings, "OPENAI_API_KEY", "")
        )
        self.client = openai.AsyncOpenAI(api_key=getattr(settings, "OPENAI_API_KEY", "") or "sk-mock")
        self.model = settings.OPENAI_MODEL

    async def analyze(
        self,
        transcript: str,
        documents: List[Tuple[str, str, str]],
    ) -> Dict[str, Any]:
        """
        documents: list of (document_id, filename, ocr_text) tuples for the same case.
        Returns: {entities, corroborations, uncorroborated, story_leads, mode}.
        """
        if not (transcript or "").strip():
            return {
                "mode": "no_transcript",
                "entities": {},
                "corroborations": [],
                "uncorroborated": [],
                "story_leads": [],
            }

        transcript_entities = extract_entities(transcript)
        # Aggregate per-doc OCR text into one combined corpus + per-doc map for evidence.
        doc_corpus = "\n".join(t or "" for _, _, t in documents)
        doc_text_by_id = {did: (t or "") for did, _, t in documents}
        doc_name_by_id = {did: name for did, name, _ in documents}

        corroborations: list[dict] = []
        uncorroborated: list[dict] = []
        story_leads: list[dict] = []

        for etype, entities in transcript_entities.items():
            for ent in entities:
                t_snips = _entity_snippets(transcript, ent)
                # Per-doc evidence: collect any document where it appears.
                doc_evidence: list[dict] = []
                for did, name, text in documents:
                    snips = _entity_snippets(text or "", ent)
                    if snips:
                        doc_evidence.append({
                            "document_id": str(did),
                            "filename": name,
                            "snippets": snips,
                        })
                conf = _confidence(etype, len(t_snips), sum(len(d["snippets"]) for d in doc_evidence))
                record = {
                    "entity": ent,
                    "type": etype,
                    "transcript_snippets": t_snips,
                    "document_evidence": doc_evidence,
                    "confidence": conf,
                }
                if doc_evidence:
                    corroborations.append(record)
                    if conf >= 0.6:
                        story_leads.append({
                            "lead": f"Source claim involving {ent!r} is corroborated by {len(doc_evidence)} document(s).",
                            "entity": ent,
                            "type": etype,
                            "confidence": conf,
                            "voice_quote": t_snips[0] if t_snips else "",
                            "document_quotes": [
                                {"document_id": d["document_id"], "filename": d["filename"], "quote": d["snippets"][0]}
                                for d in doc_evidence
                            ],
                        })
                else:
                    uncorroborated.append(record)

        result: Dict[str, Any] = {
            "mode": "deterministic" if self.mock_mode else "gpt_attempted",
            "entities": transcript_entities,
            "corroborations": sorted(corroborations, key=lambda r: -r["confidence"]),
            "uncorroborated": uncorroborated,
            "story_leads": sorted(story_leads, key=lambda r: -r["confidence"]),
        }

        if self.mock_mode:
            return result

        try:
            import json
            prompt = (
                "You are an investigative-journalism research analyst. Given a "
                "source-interview transcript and the OCR text of related case "
                "documents, identify story leads. For each lead, return: lead (one "
                "sentence), entity, type (person/org/money/date/place/other), "
                "confidence (0-1), voice_quote (verbatim from transcript), and "
                "document_quotes (list of {filename, quote}).\n\n"
                f"TRANSCRIPT:\n{transcript[:2000]}\n\n"
                f"DOCUMENT CORPUS (truncated):\n{doc_corpus[:2500]}\n\n"
                "Return ONLY valid JSON: {\"story_leads\":[...]}."
            )
            resp = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                timeout=20,
                response_format={"type": "json_object"},
            )
            payload = json.loads(resp.choices[0].message.content or "{}")
            gpt_leads = payload.get("story_leads", []) or []
            if gpt_leads:
                result["story_leads"] = sorted(gpt_leads, key=lambda r: -float(r.get("confidence", 0)))
                result["mode"] = "gpt"
        except Exception as e:
            result["error"] = str(e)[:200]
            result["mode"] = "fallback"
        return result
