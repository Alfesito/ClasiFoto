"""Destination planning, duplicate handling and non-destructive copies."""

from __future__ import annotations

import os
import shutil
import tempfile
from collections import defaultdict
from pathlib import Path, PurePosixPath

from clasifoto.classification import month_folder
from clasifoto.integrity import same_content, sha256_file
from clasifoto.models import Assignment, MediaItem
from clasifoto.scanner import SUPPORTED_EXTENSIONS


def destination_relative_path(item: MediaItem, assignment: Assignment) -> str:
    filename = Path(item.relative_path).name
    if assignment.category == "screenshots":
        root = str(assignment.year) if assignment.year is not None else "SIN_AÑO"
        return PurePosixPath(root, "Capturas", filename).as_posix()
    if assignment.category == "no_year":
        return PurePosixPath("SIN_AÑO", filename).as_posix()
    if assignment.category == "no_month":
        return PurePosixPath(str(assignment.year), "SIN_MES", filename).as_posix()
    if assignment.year is None or assignment.month is None:
        raise ValueError("La asignación mensual requiere año y mes.")
    parts = [str(assignment.year), month_folder(assignment.month)]
    if assignment.category == "trip" and assignment.trip_name:
        parts.append(assignment.trip_name)
    parts.append(filename)
    return PurePosixPath(*parts).as_posix()


def _media_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for current, dirs, names in os.walk(root, followlinks=False):
        base = Path(current)
        dirs[:] = [name for name in dirs if not (base / name).is_symlink()]
        for name in names:
            path = base / name
            if not path.is_symlink() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(path)
    return files


def find_duplicate_source_items(items: list[MediaItem]) -> tuple[dict[str, str], dict[str, str]]:
    """Map every source relative path to its representative, by exact bytes."""
    ordered = sorted(items, key=lambda item: (item.relative_path.casefold(), item.relative_path))
    representatives: dict[str, list[MediaItem]] = defaultdict(list)
    representative_for: dict[str, str] = {}
    duplicate_for: dict[str, str] = {}
    for item in ordered:
        digest = sha256_file(item.source_path)
        representative: MediaItem | None = None
        for existing in representatives[digest]:
            if same_content(item.source_path, existing.source_path):
                representative = existing
                break
        if representative is None:
            representatives[digest].append(item)
            representative_for[item.relative_path] = item.relative_path
        else:
            representative_for[item.relative_path] = representative.relative_path
            duplicate_for[item.relative_path] = representative.relative_path
    return representative_for, duplicate_for


def _next_free_name(target: Path) -> Path:
    counter = 2
    while True:
        candidate = target.with_name(f"{target.stem} ({counter}){target.suffix}")
        if not candidate.exists():
            return candidate
        counter += 1


def find_existing_duplicate(source: Path, destination: Path) -> Path | None:
    digest = sha256_file(source)
    for candidate in _media_files(destination):
        try:
            if candidate.stat().st_size == source.stat().st_size and sha256_file(candidate) == digest:
                if same_content(source, candidate):
                    return candidate
        except OSError:
            continue
    return None


def copy_without_overwrite(source: Path, target: Path) -> Path:
    """Copy to a temporary sibling and publish only to an unused path."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.is_file() and not target.is_symlink() and same_content(source, target):
            return target
        target = _next_free_name(target)
    fd, temp_name = tempfile.mkstemp(prefix=".clasifoto-copy-", suffix=".tmp", dir=target.parent)
    os.close(fd)
    temporary = Path(temp_name)
    try:
        shutil.copy2(source, temporary)
        if not same_content(source, temporary):
            raise OSError("La verificación de la copia no coincide con el original.")
        try:
            os.link(temporary, target)
        except FileExistsError:
            target = _next_free_name(target)
            os.link(temporary, target)
        return target
    finally:
        temporary.unlink(missing_ok=True)
