from __future__ import annotations
import hashlib
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, ConfigDict
from datetime import datetime
from app.database import get_db, AsyncSessionLocal
from app.auth import get_current_user
from app.models.user import User
from app.models.investigation_case import InvestigationCase
from app.models.document import InvestigativeDocument
from app.services.document_analyzer import DocumentAnalyzer
from app.services.audit_service import AuditService
from app.services.storage_service import (
    UploadTooLargeError,
    MAX_UPLOAD_BYTES,
    get_storage,
)

ALLOWED_DOC_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "text/plain",
}

# PDF / image magic-byte sniffs. Header trust alone is spoofable.
_MAGIC_SIGNATURES = (
    (b"%PDF-", "application/pdf"),
    (b"\xff\xd8\xff", "image/jpeg"),
    (b"\x89PNG\r\n\x1a\n", "image/png"),
    (b"II*\x00", "image/tiff"),
    (b"MM\x00*", "image/tiff"),
    (b"PK\x03\x04", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    (b"\xd0\xcf\x11\xe0", "application/msword"),
)


def _hash_ip(request: Request) -> str:
    """Hash IP for audit log (avoids storing PII)."""
    client_ip = (request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
                 or (request.client.host if request.client else ""))
    return hashlib.sha256(client_ip.encode()).hexdigest()[:32] if client_ip else ""


router = APIRouter(prefix="/documents", tags=["documents"])


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    status: str
    message: str
    sha256: str
    size_bytes: int


class DocumentResponse(BaseModel):
    id: uuid.UUID
    case_id: uuid.UUID
    filename: str
    content_type: str
    doc_type: str
    file_size_bytes: int
    page_count: int
    language_detected: str
    source_credibility_score: int
    tlp_classification: str
    ingestion_status: str
    entities_extracted: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def from_orm_doc(cls, doc: InvestigativeDocument) -> "DocumentResponse":
        data = {c.name: getattr(doc, c.name) for c in doc.__table__.columns}
        data["entities_extracted"] = doc.get_entities()
        return cls.model_validate(data)


async def _run_entity_extraction(document_id: uuid.UUID) -> None:
    """Background task: read OCR text (if any) and extract entities into DB."""
    async with AsyncSessionLocal() as db:
        res = await db.execute(select(InvestigativeDocument).where(InvestigativeDocument.id == document_id))
        doc = res.scalar_one_or_none()
        if not doc or not doc.ocr_text:
            return
        entities = await DocumentAnalyzer.extract_entities(doc.ocr_text, doc.doc_type)
        doc.set_entities(entities)
        doc.ingestion_status = "extracted"
        await db.commit()


@router.post("/upload", response_model=DocumentUploadResponse, status_code=201)
async def upload_document(
    request: Request,
    case_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentUploadResponse:
    """Upload an evidence document. Streams to content-addressed storage with a 50 MiB hard cap."""
    if file.content_type not in ALLOWED_DOC_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. Allowed: {', '.join(sorted(ALLOWED_DOC_TYPES))}",
        )

    case_res = await db.execute(select(InvestigationCase).where(InvestigationCase.id == case_id))
    case = case_res.scalar_one_or_none()
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")

    head = await file.read(16)
    if head and not _looks_like_declared_type(head, file.content_type):
        raise HTTPException(status_code=400, detail="File content does not match declared type")
    await file.seek(0)

    storage = get_storage()
    try:
        uri, size_bytes, sha = await storage.write_stream(str(case_id), file.file)
    except UploadTooLargeError as e:
        raise HTTPException(status_code=413, detail=str(e))

    existing = await db.execute(
        select(InvestigativeDocument).where(
            (InvestigativeDocument.case_id == case_id)
            & (InvestigativeDocument.sha256_hash == sha)
        )
    )
    if dup := existing.scalar_one_or_none():
        return DocumentUploadResponse(
            document_id=str(dup.id),
            filename=dup.filename,
            status="duplicate",
            message=f"Identical file already exists in this case (sha256={sha[:12]}…)",
            sha256=sha,
            size_bytes=size_bytes,
        )

    doc = InvestigativeDocument(
        case_id=case_id,
        filename=file.filename or "unknown",
        content_type=file.content_type or "application/octet-stream",
        file_size_bytes=size_bytes,
        blob_uri=uri,
        sha256_hash=sha,
        uploaded_by_id=current_user.id,
        ingestion_status="stored",
    )
    db.add(doc)

    case.storage_used_bytes = (case.storage_used_bytes or 0) + size_bytes
    await db.commit()
    await db.refresh(doc)

    await AuditService.log_document_access(
        db=db, actor_id=current_user.id, document_id=doc.id,
        action="upload", ip_hash=_hash_ip(request),
    )
    await db.commit()

    return DocumentUploadResponse(
        document_id=str(doc.id),
        filename=doc.filename,
        status="stored",
        message="Document stored. Use POST /{id}/extract-entities to run AI analysis once OCR text is attached.",
        sha256=sha,
        size_bytes=size_bytes,
    )


def _looks_like_declared_type(head: bytes, declared: str | None) -> bool:
    if declared in ("text/plain",) or not declared:
        return True
    for sig, mime in _MAGIC_SIGNATURES:
        if head.startswith(sig) and (declared == mime or declared.startswith(mime.split("/")[0])):
            return True
    return False


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    request: Request,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    """Get document metadata."""
    result = await db.execute(select(InvestigativeDocument).where(InvestigativeDocument.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await AuditService.log_document_access(
        db=db, actor_id=current_user.id, document_id=doc.id,
        action="view", ip_hash=_hash_ip(request),
    )
    return DocumentResponse.from_orm_doc(doc)


@router.get("/{document_id}/download")
async def download_document(
    request: Request,
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Stream the raw uploaded bytes back."""
    result = await db.execute(select(InvestigativeDocument).where(InvestigativeDocument.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc or not doc.blob_uri:
        raise HTTPException(status_code=404, detail="Document not found")
    storage = get_storage()
    if not await storage.exists(doc.blob_uri):
        raise HTTPException(status_code=410, detail="Document storage object missing")
    fh = await storage.open(doc.blob_uri)
    await AuditService.log_document_access(
        db=db, actor_id=current_user.id, document_id=doc.id,
        action="download", ip_hash=_hash_ip(request),
    )

    def _stream():
        try:
            while True:
                chunk = fh.read(64 * 1024)
                if not chunk:
                    break
                yield chunk
        finally:
            fh.close()

    return StreamingResponse(
        _stream(),
        media_type=doc.content_type or "application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="{doc.filename}"'},
    )


@router.get("/case/{case_id}", response_model=list[DocumentResponse])
async def list_documents_for_case(
    case_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 50,
) -> list[DocumentResponse]:
    """List all documents in a case."""
    limit = min(max(limit, 1), 200)
    result = await db.execute(
        select(InvestigativeDocument)
        .where(InvestigativeDocument.case_id == case_id)
        .order_by(InvestigativeDocument.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    docs = result.scalars().all()
    return [DocumentResponse.from_orm_doc(d) for d in docs]


@router.post("/{document_id}/extract-entities")
async def extract_entities(
    request: Request,
    document_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Trigger AI entity extraction on a document. Runs in the background; clients
    poll GET /{id} for `ingestion_status == 'extracted'`."""
    result = await db.execute(select(InvestigativeDocument).where(InvestigativeDocument.id == document_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if not doc.ocr_text:
        raise HTTPException(status_code=409, detail="OCR not complete; cannot extract entities yet")

    doc.ingestion_status = "extracting"
    await db.commit()
    await AuditService.log_document_access(
        db=db, actor_id=current_user.id, document_id=doc.id,
        action="extract", ip_hash=_hash_ip(request),
    )
    background_tasks.add_task(_run_entity_extraction, document_id)
    return {"document_id": str(document_id), "status": "extracting"}


@router.get("", response_model=list[DocumentResponse])
async def search_documents(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    query: str | None = None,
    case_id: uuid.UUID | None = None,
    doc_type: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> list[DocumentResponse]:
    """Search documents with filters. `query` substring-matches `filename` and `ocr_text`."""
    limit = min(max(limit, 1), 200)
    stmt = select(InvestigativeDocument)

    if case_id:
        stmt = stmt.where(InvestigativeDocument.case_id == case_id)
    if doc_type:
        stmt = stmt.where(InvestigativeDocument.doc_type == doc_type)
    if query:
        like = f"%{query}%"
        stmt = stmt.where(
            (InvestigativeDocument.filename.ilike(like))
            | (InvestigativeDocument.ocr_text.ilike(like))
        )

    stmt = stmt.order_by(InvestigativeDocument.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    docs = result.scalars().all()
    return [DocumentResponse.from_orm_doc(d) for d in docs]


__all__ = ["router", "MAX_UPLOAD_BYTES"]
