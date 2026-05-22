from __future__ import annotations
import uuid
import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict
from datetime import datetime, timezone
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.entity import Entity
from app.models.document import InvestigativeDocument

router = APIRouter(prefix="/entities", tags=["entities"])


class EntityCreate(BaseModel):
    case_id: uuid.UUID
    canonical_name: str
    entity_type: str
    aliases: list[str] | None = None
    risk_level: str = "unknown"


class EntityUpdate(BaseModel):
    canonical_name: str | None = None
    entity_type: str | None = None
    aliases: list[str] | None = None
    risk_level: str | None = None


class EntityResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    canonical_name: str
    entity_type: str
    aliases: str
    risk_level: str
    mention_count: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


@router.post("", response_model=EntityResponse, status_code=201)
async def create_entity(
    entity_data: EntityCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EntityResponse:
    """Create a new entity in the knowledge graph."""
    entity = Entity(
        case_id=entity_data.case_id,
        canonical_name=entity_data.canonical_name,
        entity_type=entity_data.entity_type,
        risk_level=entity_data.risk_level,
    )
    if entity_data.aliases:
        entity.set_aliases(entity_data.aliases)

    db.add(entity)
    await db.commit()
    await db.refresh(entity)
    return EntityResponse.model_validate(entity)


@router.get("/{entity_id}", response_model=EntityResponse)
async def get_entity(
    entity_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EntityResponse:
    """Get entity details."""
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")
    return EntityResponse.model_validate(entity)


@router.get("/case/{case_id}", response_model=list[EntityResponse])
async def list_entities_for_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    entity_type: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[EntityResponse]:
    """List entities in a case."""
    stmt = select(Entity).where(Entity.case_id == case_id)

    if entity_type:
        stmt = stmt.where(Entity.entity_type == entity_type)

    stmt = stmt.offset(skip).limit(limit)
    result = await db.execute(stmt)
    entities = result.scalars().all()
    return [EntityResponse.model_validate(e) for e in entities]


@router.patch("/{entity_id}", response_model=EntityResponse)
async def update_entity(
    entity_id: uuid.UUID,
    entity_data: EntityUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EntityResponse:
    """Update entity details."""
    result = await db.execute(select(Entity).where(Entity.id == entity_id))
    entity = result.scalar_one_or_none()
    if not entity:
        raise HTTPException(status_code=404, detail="Entity not found")

    if entity_data.canonical_name is not None:
        entity.canonical_name = entity_data.canonical_name
    if entity_data.entity_type is not None:
        entity.entity_type = entity_data.entity_type
    if entity_data.aliases is not None:
        entity.set_aliases(entity_data.aliases)
    if entity_data.risk_level is not None:
        entity.risk_level = entity_data.risk_level

    entity.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(entity)
    return EntityResponse.model_validate(entity)


@router.post("/case/{case_id}/recompute-mentions")
async def recompute_mention_counts(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Recompute entity mention counts from document co-occurrences.

    Scans all documents in the case, parses their extracted entity lists,
    and counts how many documents mention each canonical entity name or any of its aliases.
    """
    # Load all entities for the case
    ents_result = await db.execute(select(Entity).where(Entity.case_id == case_id))
    entities = ents_result.scalars().all()

    # Load all documents for the case that have extracted entities
    docs_result = await db.execute(
        select(InvestigativeDocument).where(InvestigativeDocument.case_id == case_id)
    )
    documents = docs_result.scalars().all()

    # Build a list of all extracted name strings per document (flattened)
    doc_mention_sets: list[set[str]] = []
    for doc in documents:
        try:
            extracted: dict = json.loads(doc.entities_extracted or "{}")
        except (json.JSONDecodeError, ValueError):
            extracted = {}
        # Flatten all arrays in the extraction result into one lowercase set
        names: set[str] = set()
        for items in extracted.values():
            if isinstance(items, list):
                for item in items:
                    if isinstance(item, str):
                        names.add(item.lower().strip())
        doc_mention_sets.append(names)

    updated = 0
    for entity in entities:
        # Build the full name set for this entity (canonical + aliases)
        search_names: set[str] = {entity.canonical_name.lower().strip()}
        try:
            aliases: list[str] = json.loads(entity.aliases or "[]")
            for a in aliases:
                if isinstance(a, str):
                    search_names.add(a.lower().strip())
        except (json.JSONDecodeError, ValueError):
            pass

        # Count documents that contain any of this entity's names as a substring match
        count = 0
        for doc_names in doc_mention_sets:
            # Check if any entity search name appears in any document extracted name
            matched = False
            for ent_name in search_names:
                for doc_name in doc_names:
                    if ent_name in doc_name or doc_name in ent_name:
                        matched = True
                        break
                if matched:
                    break
            if matched:
                count += 1

        if entity.mention_count != count:
            entity.mention_count = count
            updated += 1

    await db.commit()
    return {
        "case_id": str(case_id),
        "entities_updated": updated,
        "total_entities": len(entities),
        "total_documents_scanned": len(documents),
    }


@router.post("/{entity_id_a}/merge/{entity_id_b}")
async def merge_entities(
    entity_id_a: uuid.UUID,
    entity_id_b: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> EntityResponse:
    """Merge duplicate entities."""
    result_a = await db.execute(select(Entity).where(Entity.id == entity_id_a))
    entity_a = result_a.scalar_one_or_none()
    if not entity_a:
        raise HTTPException(status_code=404, detail="Entity A not found")

    result_b = await db.execute(select(Entity).where(Entity.id == entity_id_b))
    entity_b = result_b.scalar_one_or_none()
    if not entity_b:
        raise HTTPException(status_code=404, detail="Entity B not found")

    aliases_a = entity_a.get_aliases()
    aliases_b = entity_b.get_aliases()
    merged_aliases = list(set(aliases_a + aliases_b + [entity_b.canonical_name]))
    entity_a.set_aliases(merged_aliases)

    entity_a.mention_count += entity_b.mention_count
    await db.delete(entity_b)
    await db.commit()
    await db.refresh(entity_a)

    return EntityResponse.model_validate(entity_a)
