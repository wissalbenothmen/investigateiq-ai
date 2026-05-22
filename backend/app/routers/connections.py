from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.connection import EntityConnection

router = APIRouter(prefix="/connections", tags=["connections"])


class ConnectionCreate(BaseModel):
    case_id: uuid.UUID
    from_entity_id: uuid.UUID
    to_entity_id: uuid.UUID
    connection_type: str
    confidence: int = 50
    evidence_docs: list[str] | None = None


class ConnectionResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    from_entity_id: uuid.UUID
    to_entity_id: uuid.UUID
    connection_type: str
    confidence: int
    evidence_docs: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


@router.post("", response_model=ConnectionResponse, status_code=201)
async def create_connection(
    conn_data: ConnectionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConnectionResponse:
    """Create a relationship edge between two entities."""
    conn = EntityConnection(
        case_id=conn_data.case_id,
        from_entity_id=conn_data.from_entity_id,
        to_entity_id=conn_data.to_entity_id,
        connection_type=conn_data.connection_type,
        confidence=conn_data.confidence,
    )
    if conn_data.evidence_docs:
        conn.set_evidence_docs(conn_data.evidence_docs)

    db.add(conn)
    await db.commit()
    await db.refresh(conn)
    return ConnectionResponse.model_validate(conn)


@router.get("/{connection_id}", response_model=ConnectionResponse)
async def get_connection(
    connection_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConnectionResponse:
    """Get connection details."""
    result = await db.execute(select(EntityConnection).where(EntityConnection.id == connection_id))
    conn = result.scalar_one_or_none()
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    return ConnectionResponse.model_validate(conn)


@router.get("/entity/{entity_id}", response_model=list[ConnectionResponse])
async def get_entity_connections(
    entity_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    direction: str = "both",
) -> list[ConnectionResponse]:
    """Get all connections for an entity."""
    if direction == "outgoing":
        stmt = select(EntityConnection).where(EntityConnection.from_entity_id == entity_id)
    elif direction == "incoming":
        stmt = select(EntityConnection).where(EntityConnection.to_entity_id == entity_id)
    else:
        from sqlalchemy import or_

        stmt = select(EntityConnection).where(
            or_(
                EntityConnection.from_entity_id == entity_id,
                EntityConnection.to_entity_id == entity_id,
            )
        )

    result = await db.execute(stmt)
    connections = result.scalars().all()
    return [ConnectionResponse.model_validate(c) for c in connections]


@router.get("/case/{case_id}/graph")
async def get_graph_data(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get graph data for visualization (nodes and edges)."""
    from app.models.entity import Entity

    entities_result = await db.execute(select(Entity).where(Entity.case_id == case_id))
    entities = entities_result.scalars().all()

    conns_result = await db.execute(select(EntityConnection).where(EntityConnection.case_id == case_id))
    connections = conns_result.scalars().all()

    nodes = [
        {
            "id": str(e.id),
            "label": e.canonical_name,
            "type": e.entity_type,
            "risk_level": e.risk_level,
        }
        for e in entities
    ]

    edges = [
        {
            "id": str(c.id),
            "source": str(c.from_entity_id),
            "target": str(c.to_entity_id),
            "label": c.connection_type,
            "confidence": c.confidence,
        }
        for c in connections
    ]

    return {
        "nodes": nodes,
        "edges": edges,
        "node_count": len(nodes),
        "edge_count": len(edges),
    }


@router.delete("/{connection_id}")
async def delete_connection(
    connection_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Delete a connection."""
    result = await db.execute(select(EntityConnection).where(EntityConnection.id == connection_id))
    conn = result.scalar_one_or_none()
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")

    await db.delete(conn)
    await db.commit()
    return {"status": "deleted", "connection_id": str(connection_id)}
