"""Shared domain models for scanning, classification and organization."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


from clasifoto.media import MediaItem


@dataclass(frozen=True)
class Assignment:
    year: int | None
    month: int | None
    category: str
    trip_name: str | None
    reason: str


@dataclass
class ItemResult:
    item: MediaItem
    assignment: Assignment
    destination_relative_path: str | None
    status: str
    error: str | None = None


@dataclass
class RunResult:
    status: str = "completada"
    items: list[ItemResult] = field(default_factory=list)
    ignored_count: int = 0
    errors: list[str] = field(default_factory=list)
    run_id: str = ""
    started_at: str = ""
    finished_at: str = ""

    def counts(self) -> dict[str, int]:
        values = {
            "copied": 0,
            "already_present": 0,
            "duplicates_skipped": 0,
            "source_modified": 0,
            "metadata_errors": 0,
            "manifest_errors": sum("manifiesto" in error.casefold() for error in self.errors),
            "failed": 0,
        }
        for result in self.items:
            if result.status in values:
                values[result.status] += 1
            if result.item.metadata_error:
                values["metadata_errors"] += 1
        values["ignored_unsupported"] = self.ignored_count
        return values


@dataclass(frozen=True)
class ScanResult:
    media_paths: tuple[Path, ...]
    ignored_count: int
    errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class Manifest:
    schema_version: int
    items: tuple[dict[str, Any], ...]
    runs: tuple[dict[str, Any], ...]
