from __future__ import annotations
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timezone
from app.database import get_db
from app.auth import get_current_user
from app.models.user import User
from app.models.entity import Entity
from app.models.connection import EntityConnection
from app.models.document import InvestigativeDocument
from app.models.timeline_event import TimelineEvent
from app.services.credibility_scorer import CredibilityScorer

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/case/{case_id}/overview")
async def case_analytics_overview(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get analytics overview for a case."""
    entity_count_result = await db.execute(
        select(func.count(Entity.id)).where(Entity.case_id == case_id)
    )
    entity_count = entity_count_result.scalar() or 0

    doc_count_result = await db.execute(
        select(func.count(InvestigativeDocument.id)).where(InvestigativeDocument.case_id == case_id)
    )
    doc_count = doc_count_result.scalar() or 0

    conn_count_result = await db.execute(
        select(func.count(EntityConnection.id)).where(EntityConnection.case_id == case_id)
    )
    conn_count = conn_count_result.scalar() or 0

    event_count_result = await db.execute(
        select(func.count(TimelineEvent.id)).where(TimelineEvent.case_id == case_id)
    )
    event_count = event_count_result.scalar() or 0

    size_result = await db.execute(
        select(func.sum(InvestigativeDocument.file_size_bytes)).where(
            InvestigativeDocument.case_id == case_id
        )
    )
    total_size_bytes = size_result.scalar() or 0

    # Correct SI conversion: use binary gigabytes (1 GiB = 1024^3 bytes)
    storage_gb = round(total_size_bytes / (1024 ** 3), 6)
    storage_display_gb = round(total_size_bytes / (1024 ** 3), 4)

    return {
        "case_id": str(case_id),
        "entity_count": entity_count,
        "document_count": doc_count,
        "connection_count": conn_count,
        "timeline_events": event_count,
        "total_storage_bytes": total_size_bytes,
        "total_storage_gb": storage_display_gb,
        "analytics_timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/case/{case_id}/entity-network")
async def entity_network_stats(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get network statistics for entities."""
    entities_result = await db.execute(select(Entity).where(Entity.case_id == case_id))
    entities = entities_result.scalars().all()

    conns_result = await db.execute(select(EntityConnection).where(EntityConnection.case_id == case_id))
    connections = conns_result.scalars().all()

    if not entities:
        return {
            "node_count": 0,
            "edge_count": 0,
            "density": 0.0,
            "by_type": {},
            "by_risk_level": {},
        }

    node_count = len(entities)
    edge_count = len(connections)

    density = (2 * edge_count) / (node_count * (node_count - 1)) if node_count > 1 else 0.0

    by_type = {}
    for entity in entities:
        by_type[entity.entity_type] = by_type.get(entity.entity_type, 0) + 1

    by_risk = {}
    for entity in entities:
        by_risk[entity.risk_level] = by_risk.get(entity.risk_level, 0) + 1

    degree_centrality = {}
    for entity in entities:
        out_degree = sum(1 for c in connections if c.from_entity_id == entity.id)
        in_degree = sum(1 for c in connections if c.to_entity_id == entity.id)
        degree_centrality[entity.canonical_name] = out_degree + in_degree

    sorted_centrality = sorted(degree_centrality.items(), key=lambda x: x[1], reverse=True)[:5]

    return {
        "node_count": node_count,
        "edge_count": edge_count,
        "density": round(density, 3),
        "by_type": by_type,
        "by_risk_level": by_risk,
        "top_connected_entities": [{"name": name, "degree": degree} for name, degree in sorted_centrality],
    }


@router.get("/case/{case_id}/document-coverage")
async def document_coverage_analysis(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Get document type coverage analysis."""
    docs_result = await db.execute(select(InvestigativeDocument).where(InvestigativeDocument.case_id == case_id))
    documents = docs_result.scalars().all()

    by_type = {}
    by_status = {}
    by_credibility = {}

    for doc in documents:
        by_type[doc.doc_type] = by_type.get(doc.doc_type, 0) + 1
        by_status[doc.ingestion_status] = by_status.get(doc.ingestion_status, 0) + 1

        credibility_label = CredibilityScorer.get_credibility_label(doc.source_credibility_score)
        by_credibility[credibility_label] = by_credibility.get(credibility_label, 0) + 1

    average_credibility = (
        sum(doc.source_credibility_score for doc in documents) / len(documents)
        if documents
        else 0
    )

    return {
        "total_documents": len(documents),
        "by_type": by_type,
        "by_ingestion_status": by_status,
        "by_credibility_level": by_credibility,
        "average_credibility_score": round(average_credibility, 1),
    }


@router.get("/case/{case_id}/timeline-completeness")
async def timeline_completeness_analysis(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Analyze timeline completeness."""
    events_result = await db.execute(
        select(TimelineEvent).where(TimelineEvent.case_id == case_id).order_by(TimelineEvent.event_date)
    )
    events = events_result.scalars().all()

    if len(events) < 2:
        return {
            "total_events": len(events),
            "event_types": {},
            "coverage_percentage": 0.0,
            "gaps": [],
        }

    by_significance = {}
    for event in events:
        by_significance[event.significance] = by_significance.get(event.significance, 0) + 1

    start_date = events[0].event_date
    end_date = events[-1].event_date
    total_days = (end_date - start_date).days + 1
    days_with_events = len(set(e.event_date for e in events))

    coverage_percentage = (days_with_events / total_days * 100) if total_days > 0 else 0

    gaps = []
    for i in range(len(events) - 1):
        gap_days = (events[i + 1].event_date - events[i].event_date).days
        if gap_days > 30:
            gaps.append(
                {
                    "gap_days": gap_days,
                    "from": events[i].event_date.isoformat(),
                    "to": events[i + 1].event_date.isoformat(),
                }
            )

    return {
        "total_events": len(events),
        "by_significance": by_significance,
        "date_span_days": total_days,
        "coverage_percentage": round(coverage_percentage, 1),
        "significant_gaps_count": len(gaps),
        "gaps": gaps[:10],
    }


@router.get("/case/{case_id}/credibility-distribution")
async def credibility_distribution(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Analyze source credibility score distribution."""
    docs_result = await db.execute(select(InvestigativeDocument).where(InvestigativeDocument.case_id == case_id))
    documents = docs_result.scalars().all()

    if not documents:
        return {"distribution": {}, "average_score": 0, "median_score": 0}

    scores = [doc.source_credibility_score for doc in documents]
    scores_sorted = sorted(scores)

    distribution = {
        "very_low_0_30": sum(1 for s in scores if s < 30),
        "low_30_50": sum(1 for s in scores if 30 <= s < 50),
        "moderate_50_70": sum(1 for s in scores if 50 <= s < 70),
        "high_70_85": sum(1 for s in scores if 70 <= s < 85),
        "very_high_85_100": sum(1 for s in scores if s >= 85),
    }

    average = sum(scores) / len(scores)
    median = scores_sorted[len(scores_sorted) // 2]

    return {
        "distribution": distribution,
        "average_score": round(average, 1),
        "median_score": median,
        "min_score": min(scores),
        "max_score": max(scores),
        "total_documents_scored": len(documents),
    }
