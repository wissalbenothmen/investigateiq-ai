from __future__ import annotations
import uuid
import json
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert
from app.models.audit_log import AuditLog


class AuditService:
    """Strict document access audit trail for journalist shield law protection."""

    @staticmethod
    async def log_access(
        db: AsyncSession,
        actor_id: uuid.UUID,
        action_type: str,
        target_type: str,
        target_id: uuid.UUID,
        metadata: dict | None = None,
        ip_hash: str | None = None,
    ) -> None:
        """Log an access event immutably."""
        log_entry = AuditLog(
            actor_id=actor_id,
            action_type=action_type,
            target_type=target_type,
            target_id=target_id,
            timestamp=datetime.now(timezone.utc),
            ip_hash=ip_hash,
            metadata_json=json.dumps(metadata or {}),
        )
        db.add(log_entry)
        await db.flush()

    @staticmethod
    async def log_document_access(
        db: AsyncSession,
        actor_id: uuid.UUID,
        document_id: uuid.UUID,
        action: str,
        ip_hash: str | None = None,
    ) -> None:
        """Log document access (view, download, export)."""
        await AuditService.log_access(
            db=db,
            actor_id=actor_id,
            action_type=f"document_{action}",
            target_type="document",
            target_id=document_id,
            ip_hash=ip_hash,
        )

    @staticmethod
    async def log_export(
        db: AsyncSession,
        actor_id: uuid.UUID,
        project_id: uuid.UUID,
        export_type: str,
        document_count: int,
        ip_hash: str | None = None,
    ) -> None:
        """Log evidence package export."""
        await AuditService.log_access(
            db=db,
            actor_id=actor_id,
            action_type="export_evidence_package",
            target_type="project",
            target_id=project_id,
            metadata={"export_type": export_type, "document_count": document_count},
            ip_hash=ip_hash,
        )

    @staticmethod
    async def log_data_modification(
        db: AsyncSession,
        actor_id: uuid.UUID,
        target_type: str,
        target_id: uuid.UUID,
        change_summary: str,
        old_values: dict | None = None,
        new_values: dict | None = None,
    ) -> None:
        """Log data modifications with before/after values."""
        await AuditService.log_access(
            db=db,
            actor_id=actor_id,
            action_type=f"{target_type}_modified",
            target_type=target_type,
            target_id=target_id,
            metadata={
                "change_summary": change_summary,
                "old_values": old_values or {},
                "new_values": new_values or {},
            },
        )

    @staticmethod
    async def detect_suspicious_access(db: AsyncSession, actor_id: uuid.UUID, window_hours: int = 24) -> list[dict]:
        """Detect suspicious access patterns (e.g., bulk downloads)."""
        from sqlalchemy import select
        from app.models.audit_log import AuditLog

        cutoff = datetime.now(timezone.utc) - __import__("datetime").timedelta(hours=window_hours)
        result = await db.execute(
            select(AuditLog).where(
                (AuditLog.actor_id == actor_id) & (AuditLog.timestamp >= cutoff)
            )
        )
        logs = result.scalars().all()

        suspicious_patterns = []

        export_count = sum(1 for log in logs if "export" in log.action_type)
        if export_count > 5:
            suspicious_patterns.append(
                {
                    "pattern": "bulk_export",
                    "count": export_count,
                    "severity": "high",
                    "description": f"User exported {export_count} evidence packages in {window_hours} hours",
                }
            )

        doc_access_count = sum(1 for log in logs if "document" in log.action_type)
        if doc_access_count > 100:
            suspicious_patterns.append(
                {
                    "pattern": "bulk_document_access",
                    "count": doc_access_count,
                    "severity": "medium",
                    "description": f"User accessed {doc_access_count} documents in {window_hours} hours",
                }
            )

        ip_hashes = [log.ip_hash for log in logs if log.ip_hash]
        unique_ips = set(ip_hashes)
        if len(unique_ips) > 3:
            suspicious_patterns.append(
                {
                    "pattern": "multiple_ip_addresses",
                    "count": len(unique_ips),
                    "severity": "high",
                    "description": f"User accessed from {len(unique_ips)} different IP addresses",
                }
            )

        return suspicious_patterns
