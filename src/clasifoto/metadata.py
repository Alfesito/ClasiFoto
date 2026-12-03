"""Read and normalize local capture dates without modifying media."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from clasifoto.models import MediaItem


@dataclass(frozen=True)
class ParsedDate:
    value: datetime
    has_time: bool


@dataclass(frozen=True)
class PartialDate:
    year: int | None
    month: int | None


def parse_metadata_date(value: object) -> ParsedDate | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or text.startswith("0000"):
        return None
    text = re.sub(r"\s*([+-]\d{2}:?\d{2}|Z)$", "", text)
    patterns = (
        ("%Y:%m:%d %H:%M:%S", True),
        ("%Y-%m-%d %H:%M:%S", True),
        ("%Y-%m-%dT%H:%M:%S", True),
        ("%Y:%m:%d", False),
        ("%Y-%m-%d", False),
    )
    for pattern, has_time in patterns:
        try:
            return ParsedDate(datetime.strptime(text, pattern), has_time)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(text)
        return ParsedDate(parsed.replace(tzinfo=None), "T" in text or " " in text)
    except ValueError:
        return None


def parse_partial_metadata_date(value: object) -> PartialDate | None:
    """Retain a valid year/month hint when a complete original date is absent."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    match = re.fullmatch(r"(\d{4})(?:(:|-)(\d{2}))?", text)
    if not match:
        return None
    year = int(match.group(1))
    month_text = match.group(3)
    if year < 1:
        return None
    month = int(month_text) if month_text else None
    if month is not None and not 1 <= month <= 12:
        return None
    return PartialDate(year, month)


class ExifToolReader:
    """Small read-only ExifTool adapter; the runner is injectable for tests."""

    def __init__(
        self,
        executable: str | None = None,
        runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    ) -> None:
        self.executable = executable or shutil.which("exiftool")
        self.runner = runner

    def read(self, path: Path) -> tuple[dict[str, object] | None, str | None]:
        if not self.executable:
            return None, "No se encontró ExifTool; no se pudieron leer metadatos originales."
        try:
            completed = self.runner(
                [self.executable, "-json", "-G1", "-s", "-time:all", str(path)],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            return None, f"Error al leer metadatos: {exc}"
        if completed.returncode != 0 and not completed.stdout.strip():
            message = completed.stderr.strip() or "ExifTool devolvió un error sin detalles."
            return None, message
        try:
            records = json.loads(completed.stdout)
            if not isinstance(records, list) or not records or not isinstance(records[0], dict):
                return None, "ExifTool no devolvió un registro de metadatos válido."
            warning = completed.stderr.strip() or None
            return records[0], warning
        except (json.JSONDecodeError, TypeError) as exc:
            return None, f"No se pudieron interpretar los metadatos: {exc}"


_IMAGE_DATE_TAGS = (
    "EXIF:DateTimeOriginal",
    "XMP:DateCreated",
    "IPTC:DateCreated",
)
_VIDEO_DATE_TAGS = (
    "QuickTime:CreateDate",
    "QuickTime:CreationDate",
    "QuickTime:MediaCreateDate",
)


def original_capture_date(
    tags: dict[str, object] | None,
    media_type: str,
) -> tuple[ParsedDate | None, str | None, str | None, PartialDate | None]:
    if tags is None:
        return None, None, "No hay metadatos originales legibles.", None
    candidates = _VIDEO_DATE_TAGS if media_type == "video" else _IMAGE_DATE_TAGS
    found: list[tuple[str, ParsedDate]] = []
    partial: list[tuple[str, PartialDate]] = []
    for tag in candidates:
        parsed = parse_metadata_date(tags.get(tag))
        if parsed:
            found.append((tag, parsed))
        else:
            partial_date = parse_partial_metadata_date(tags.get(tag))
            if partial_date:
                partial.append((tag, partial_date))
    distinct = {parsed.value for _, parsed in found}
    if len(distinct) > 1:
        names = ", ".join(name for name, _ in found)
        return None, None, f"Hay fechas originales válidas contradictorias en {names}.", None
    if not found:
        if partial:
            return None, None, None, partial[0][1]
        return None, None, None, None
    tag, parsed = found[0]
    return parsed, f"original_metadata:{tag}", None, None


def inspect_media(path: Path, source_root: Path, reader: ExifToolReader) -> MediaItem:
    extension = path.suffix.lower()
    media_type = "video" if extension == ".mp4" else "image"
    tags, read_error = reader.read(path)
    parsed, source, conflict, partial = original_capture_date(tags, media_type)
    metadata_error = read_error or conflict
    if parsed is not None:
        return MediaItem(
            path,
            path.relative_to(source_root).as_posix(),
            media_type,
            parsed.value,
            source or "original_metadata",
            parsed.has_time,
            metadata_error,
        )
    try:
        modified = datetime.fromtimestamp(path.stat().st_mtime)
    except OSError as exc:
        return MediaItem(
            path,
            path.relative_to(source_root).as_posix(),
            media_type,
            None,
            "unknown",
            False,
            metadata_error or f"No se pudo leer la fecha de modificación: {exc}",
            partial.year if partial else None,
            partial.month if partial else None,
        )
    return MediaItem(
        path,
        path.relative_to(source_root).as_posix(),
        media_type,
        modified,
        "filesystem_mtime_estimated",
        True,
        metadata_error,
    )
