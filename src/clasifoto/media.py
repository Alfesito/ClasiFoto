"""Normalized media item model shared by the core modules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class MediaItem:
    source_path: Path
    relative_path: str
    media_type: str
    captured_at: datetime | None = None
    date_source: str = "unknown"
    date_has_time: bool = False
    metadata_error: str | None = None
    year_hint: int | None = None
    month_hint: int | None = None
