"""Entity-relationship extraction. Migrated to async OpenAI v1 SDK; the v0
`openai.ChatCompletion.create` path used previously was removed in openai>=1.0."""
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


class EntityLinker:
    """Identify relationships between entities using GPT-4.1 Mini."""

    @staticmethod
    async def extract_relationships(text: str, entity_names: list[str]) -> list[dict[str, Any]]:
        if len(entity_names) < 2:
            return []
        entities_str = ", ".join(entity_names[:20])
        prompt = f"""Analyze the following text and identify relationships between these entities:
{entities_str}

Return a JSON object with one key "relationships" — an array of objects:
{{ "relationships": [
  {{
    "from_entity": "Entity A",
    "to_entity":   "Entity B",
    "relationship_type": "employed_by | owns | transacted_with | met_with | communicated_with",
    "evidence_quote": "relevant excerpt from text",
    "confidence": 0.0 to 1.0
  }}
] }}

Text:
{text[:3000]}

Return ONLY valid JSON, no markdown."""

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
            return payload.get("relationships", []) if isinstance(payload, dict) else []
        except Exception:
            return []

    @staticmethod
    async def detect_hidden_relationships(entities: list[dict], documents: list[dict]) -> list[dict[str, Any]]:
        if len(entities) < 2:
            return []
        prompt = f"""Identify IMPLICIT relationships (not directly stated) between these entities, based on ownership chains, shared addresses, transaction patterns, etc.

Entities:
{json.dumps(entities[:50], indent=2)}

Documents (titles + summaries):
{json.dumps(documents[:20], indent=2)}

Return a JSON object: {{ "inferred": [{{ "from_entity": "...", "to_entity": "...", "relationship_type": "...", "inference_basis": "...", "confidence": 0.0-1.0 }}] }}.
Return ONLY valid JSON, no markdown."""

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
            return payload.get("inferred", []) if isinstance(payload, dict) else []
        except Exception:
            return []

    @staticmethod
    async def build_connection_graph_summary(entities: list[dict], connections: list[dict]) -> dict[str, Any]:
        """Summarize network structure. Falls back to a local heuristic if OpenAI is unavailable."""
        fallback = _local_graph_summary(entities, connections)
        if not settings.OPENAI_API_KEY:
            return fallback
        prompt = f"""Given {len(entities)} entities and {len(connections)} connections, return a JSON object:
{{ "key_hubs": [list of up to 5 most-connected entity names],
   "isolated_nodes": [list of unconnected entity names, max 10],
   "network_density": 0.0-1.0,
   "clustering_coefficient": 0.0-1.0,
   "summary": "1-2 sentence description" }}.
Entities (first 50): {json.dumps([e.get('canonical_name', '') for e in entities[:50]])}
Connections (first 50): {json.dumps([{ 'from': c.get('from'), 'to': c.get('to') } for c in connections[:50]])}
Return ONLY JSON."""
        try:
            response = await _get_client().chat.completions.create(
                model=settings.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=500,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            payload = json.loads(content)
            return {**fallback, **(payload if isinstance(payload, dict) else {})}
        except Exception:
            return fallback


def _local_graph_summary(entities: list[dict], connections: list[dict]) -> dict[str, Any]:
    n = len(entities)
    e = len(connections)
    density = (2 * e) / (n * (n - 1)) if n > 1 else 0.0
    degree: dict[str, int] = {}
    for c in connections:
        for key in ("from", "to", "from_entity", "to_entity"):
            if v := c.get(key):
                degree[str(v)] = degree.get(str(v), 0) + 1
    hubs = [k for k, _ in sorted(degree.items(), key=lambda kv: kv[1], reverse=True)[:5]]
    return {
        "total_nodes": n,
        "total_edges": e,
        "key_hubs": hubs,
        "isolated_nodes": [],
        "network_density": round(density, 4),
        "clustering_coefficient": 0.0,
        "summary": f"{n} entities, {e} connections. Density {density:.3f}.",
    }
