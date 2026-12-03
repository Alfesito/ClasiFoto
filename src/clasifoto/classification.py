"""Pure classification rules for dates, screenshots and travel groups."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timedelta
from pathlib import PurePosixPath
from typing import Any, Iterable

from clasifoto.models import Assignment, MediaItem


MONTH_NAMES = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)
TRIP_WINDOW = timedelta(hours=168)


def is_screenshot(path: str) -> bool:
    stem = PurePosixPath(path).stem.casefold()
    tokens = re.split(r"[^a-z0-9]+", stem)
    return "screenshot" in tokens or "captura" in tokens


def month_folder(month: int) -> str:
    if not 1 <= month <= 12:
        raise ValueError("El mes debe estar entre 1 y 12.")
    return f"{month:02d}-{MONTH_NAMES[month - 1]}"


def _stored_trip_assignments(
    previous_items: Iterable[dict[str, Any]], source_root: str
) -> tuple[dict[str, str], dict[str, set[int]]]:
    by_source: dict[str, str] = {}
    used: dict[str, set[int]] = {}
    for record in previous_items:
        if record.get("source_root") != source_root:
            continue
        classification = record.get("classification") or {}
        trip_name = classification.get("trip_name")
        if classification.get("kind") != "trip" or not trip_name:
            continue
        rel = record.get("source_relative_path")
        if isinstance(rel, str):
            by_source[rel] = trip_name
        destination = record.get("destination_relative_path", "")
        parts = PurePosixPath(destination).parts
        if len(parts) >= 3 and parts[2].startswith("Viaje "):
            try:
                number = int(parts[2].split()[-1])
            except ValueError:
                continue
            month_key = "/".join(parts[:2])
            used.setdefault(month_key, set()).add(number)
    return by_source, used


def _quiet_days(items: list[MediaItem]) -> set[object]:
    if not items:
        return set()
    counts = Counter(item.captured_at.date() for item in items if item.captured_at)
    first = min(counts)
    last = max(counts)
    day_count = (last - first).days + 1
    days = [first + timedelta(days=index) for index in range(day_count)]
    quiet: set[object] = set()
    for left, right in zip(days, days[1:]):
        if counts[left] + counts[right] < 10:
            quiet.add(left)
            quiet.add(right)
    return quiet


def _split_on_quiet_days(items: list[MediaItem]) -> tuple[list[list[MediaItem]], set[object]]:
    quiet_days = _quiet_days(items)
    segments: list[list[MediaItem]] = []
    current: list[MediaItem] = []
    for item in items:
        if item.captured_at and item.captured_at.date() in quiet_days:
            if current:
                segments.append(current)
                current = []
            continue
        current.append(item)
    if current:
        segments.append(current)
    return segments, quiet_days


def _segment_is_trip(items: list[MediaItem]) -> bool:
    if len(items) <= 40 or not items:
        return False
    timestamps = [item.captured_at for item in items if item.captured_at]
    return bool(timestamps) and max(timestamps) - min(timestamps) < TRIP_WINDOW


def classify_items(
    items: Iterable[MediaItem],
    *,
    source_root: str,
    previous_manifest_items: Iterable[dict[str, Any]] = (),
) -> list[tuple[MediaItem, Assignment]]:
    """Assign every media item without filesystem or UI access."""
    records = list(items)
    assignments: dict[str, Assignment] = {}
    trip_by_source, used_numbers = _stored_trip_assignments(previous_manifest_items, source_root)
    eligible: list[MediaItem] = []

    for item in records:
        date = item.captured_at
        year = date.year if date else item.year_hint
        month = date.month if date else item.month_hint
        if is_screenshot(item.relative_path):
            category = "screenshots"
            reason = "El nombre contiene el término independiente screenshot o captura."
            if year is None:
                reason += " No hay año identificable."
            assignments[item.relative_path] = Assignment(year, None, category, None, reason)
        elif year is None:
            assignments[item.relative_path] = Assignment(
                None, None, "no_year", None, "No se pudo determinar un año con las fuentes disponibles."
            )
        elif month is None:
            assignments[item.relative_path] = Assignment(
                year, None, "no_month", None, "Se conoce el año, pero no el mes."
            )
        else:
            assignments[item.relative_path] = Assignment(
                year,
                month,
                "month",
                None,
                f"Fecha asignada al año {year} y al mes {month_folder(month)}.",
            )
            if date and item.date_has_time:
                eligible.append(item)

    eligible.sort(key=lambda item: (item.captured_at, item.relative_path.casefold(), item.relative_path))
    index = 0
    while index < len(eligible):
        start = eligible[index].captured_at
        assert start is not None
        limit = start + TRIP_WINDOW
        end = index
        while end < len(eligible) and eligible[end].captured_at < limit:
            end += 1
        window = eligible[index:end]
        if len(window) <= 40:
            index += 1
            continue

        segments, quiet_days = _split_on_quiet_days(window)
        quiet_dates = ", ".join(str(day) for day in sorted(quiet_days))
        for segment in segments:
            if not _segment_is_trip(segment):
                for item in segment:
                    date = item.captured_at
                    assert date is not None
                    assignments[item.relative_path] = Assignment(
                        date.year,
                        date.month,
                        "month",
                        None,
                        "El segmento no superó por sí solo el umbral de un viaje.",
                    )
                continue

            first = segment[0]
            date = first.captured_at
            assert date is not None
            month_key = f"{date.year}/{month_folder(date.month)}"
            retained_names = {
                trip_by_source[item.relative_path]
                for item in segment
                if item.relative_path in trip_by_source
            }
            if retained_names:
                trip_name = sorted(retained_names)[0]
            else:
                numbers = used_numbers.setdefault(month_key, set())
                number = 1
                while number in numbers:
                    number += 1
                numbers.add(number)
                trip_name = f"Viaje {number:02d}"
            for item in segment:
                item_date = item.captured_at
                assert item_date is not None
                assignments[item.relative_path] = Assignment(
                    date.year,
                    date.month,
                    "trip",
                    trip_name,
                    f"Agrupado con {trip_name}: más de 40 elementos en menos de 168 horas; "
                    f"ubicado bajo el mes de inicio {month_folder(date.month)} de {date.year}."
                    + (f" Se separaron días de baja actividad: {quiet_dates}." if quiet_days else ""),
                )
                trip_by_source[item.relative_path] = trip_name
        index = end

    return [(item, assignments[item.relative_path]) for item in records]
