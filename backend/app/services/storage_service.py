"""Filesystem-backed object storage. Streams uploads to a content-addressed path
keyed by sha256, so duplicate uploads collapse to one file on disk.

Production note: swap `LocalDiskStorage` for an S3- / Azure-Blob-backed implementation
behind the same `Storage` protocol. Do not introduce backwards-compatibility shims
when migrating — replace the concrete class wired in `get_storage()`.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import BinaryIO, Iterator, Protocol


# 50 MiB hard cap on individual uploads. Adjust per-tenant in a follow-up.
MAX_UPLOAD_BYTES = 50 * 1024 * 1024
CHUNK_BYTES = 1024 * 1024


class UploadTooLargeError(Exception):
    """Raised when an upload exceeds MAX_UPLOAD_BYTES."""


class Storage(Protocol):
    async def write_stream(self, case_id: str, stream: BinaryIO) -> tuple[str, int, str]:
        """Stream-write a file. Returns (uri, size_bytes, sha256_hex)."""

    async def open(self, uri: str) -> BinaryIO: ...

    async def exists(self, uri: str) -> bool: ...


class LocalDiskStorage:
    """Stores uploads under {root}/{case_id}/{sha256[:2]}/{sha256}."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for(self, case_id: str, sha256_hex: str) -> Path:
        return self.root / case_id / sha256_hex[:2] / sha256_hex

    async def write_stream(self, case_id: str, stream: BinaryIO) -> tuple[str, int, str]:
        """Stream-hash and stream-write. Computes sha256 in one pass; rejects oversize uploads."""
        h = hashlib.sha256()
        total = 0
        chunks: list[bytes] = []

        for chunk in _iter_chunks(stream, CHUNK_BYTES):
            total += len(chunk)
            if total > MAX_UPLOAD_BYTES:
                raise UploadTooLargeError(
                    f"Upload exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MiB limit"
                )
            h.update(chunk)
            chunks.append(chunk)

        sha = h.hexdigest()
        target = self._path_for(case_id, sha)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_suffix(".part")
            with tmp.open("wb") as f:
                for chunk in chunks:
                    f.write(chunk)
            os.replace(tmp, target)

        uri = f"file://{target.as_posix()}"
        return uri, total, sha

    async def open(self, uri: str):
        path = self._uri_to_path(uri)
        return path.open("rb")

    async def exists(self, uri: str) -> bool:
        try:
            return self._uri_to_path(uri).exists()
        except ValueError:
            return False

    def _uri_to_path(self, uri: str) -> Path:
        if not uri.startswith("file://"):
            raise ValueError(f"Unsupported URI scheme: {uri}")
        return Path(uri.removeprefix("file://"))


def _iter_chunks(stream: BinaryIO, chunk_bytes: int) -> Iterator[bytes]:
    while True:
        chunk = stream.read(chunk_bytes)
        if not chunk:
            break
        yield chunk


_storage: Storage | None = None


def get_storage() -> Storage:
    """Module-level singleton. Resolves storage root from env STORAGE_ROOT
    (default: ./var/storage). Wire S3/Azure here in the future."""
    global _storage
    if _storage is None:
        root = os.environ.get("STORAGE_ROOT", "./var/storage")
        _storage = LocalDiskStorage(root)
    return _storage
