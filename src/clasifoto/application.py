"""Coordinate a complete local organization run."""

from __future__ import annotations

import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from clasifoto.classification import classify_items
from clasifoto.integrity import same_content, sha256_file
from clasifoto.manifest_store import (
    MANIFEST_NAME,
    ManifestError,
    add_run_record,
    load_manifest,
    save_manifest,
    upsert_item,
)
from clasifoto.metadata import ExifToolReader, inspect_media
from clasifoto.models import Assignment, ItemResult, MediaItem, RunResult
from clasifoto.organizer import (
    copy_without_overwrite,
    destination_relative_path,
    find_duplicate_source_items,
    find_existing_duplicate,
)
from clasifoto.scanner import PathValidationError, scan_source, validate_paths


def _assignment_record(assignment: Assignment) -> dict[str, Any]:
    return {
        "year": assignment.year,
        "month": assignment.month,
        "kind": assignment.category,
        "trip_name": assignment.trip_name,
    }


def _previous_by_source(items: list[dict[str, Any]], source_root: str) -> dict[str, dict[str, Any]]:
    return {
        item["source_relative_path"]: item
        for item in items
        if item.get("source_root") == source_root and isinstance(item.get("source_relative_path"), str)
    }


def _new_item_record(
    *, source_root: str, item: MediaItem, digest: str | None, assignment: Assignment,
    destination_relative: str | None, status: str, run_id: str, error: str | None,
) -> dict[str, Any]:
    return {
        "source_root": source_root,
        "source_relative_path": item.relative_path,
        "content_sha256": digest,
        "capture_datetime": item.captured_at.isoformat() if item.captured_at else None,
        "date_source": item.date_source,
        "classification": _assignment_record(assignment),
        "destination_relative_path": destination_relative,
        "status": status,
        "reason": assignment.reason,
        "error": error,
        "last_run_id": run_id,
    }


def run_organization(
    source: Path,
    destination: Path,
    *,
    reader: ExifToolReader | None = None,
) -> RunResult:
    started = datetime.now().astimezone().isoformat(timespec="seconds")
    run_id = uuid.uuid4().hex
    result = RunResult(run_id=run_id, started_at=started)
    try:
        source, destination = validate_paths(source, destination)
        destination.mkdir(parents=True, exist_ok=True)
        manifest, _ = load_manifest(destination)
    except (PathValidationError, ManifestError, OSError) as exc:
        result.status = "fallida"
        result.errors.append(str(exc))
        result.finished_at = datetime.now().astimezone().isoformat(timespec="seconds")
        return result

    source_root = str(source)
    previous_items = manifest["items"]
    previous = _previous_by_source(previous_items, source_root)
    scan = scan_source(source, destination)
    result.ignored_count = scan.ignored_count
    result.errors.extend(scan.errors)
    if scan.errors:
        result.status = "parcial"

    metadata_reader = reader or ExifToolReader()
    media_items: list[MediaItem] = []
    for path in scan.media_paths:
        try:
            item = inspect_media(path, source, metadata_reader)
            media_items.append(item)
            if item.metadata_error:
                result.status = "parcial"
        except OSError as exc:
            relative = path.relative_to(source).as_posix()
            media_type = "video" if path.suffix.lower() == ".mp4" else "image"
            item = MediaItem(path, relative, media_type, metadata_error=str(exc))
            media_items.append(item)
            result.status = "parcial"

    classified = classify_items(
        media_items,
        source_root=source_root,
        previous_manifest_items=previous_items,
    )
    assignment_by_rel = {item.relative_path: assignment for item, assignment in classified}
    item_by_rel = {item.relative_path: item for item in media_items}
    result.ignored_count = scan.ignored_count
    try:
        source_representative, source_duplicates = find_duplicate_source_items(media_items)
    except OSError as exc:
        result.errors.append(f"No se pudieron comparar algunos contenidos: {exc}")
        result.status = "parcial"
        source_representative = {item.relative_path: item.relative_path for item in media_items}
        source_duplicates = {}

    source_destinations: dict[str, str | None] = {}
    new_records: list[dict[str, Any]] = []

    media_items.sort(key=lambda item: (item.relative_path.casefold(), item.relative_path))
    for item in media_items:
        assignment = assignment_by_rel[item.relative_path]
        desired_relative = destination_relative_path(item, assignment)
        prior = previous.get(item.relative_path)
        prior_hash = prior.get("content_sha256") if prior else None
        try:
            digest = sha256_file(item.source_path)
        except OSError as exc:
            error = f"No se pudo leer el archivo para identificar su contenido: {exc}"
            result.items.append(ItemResult(item, assignment, desired_relative, "failed", error))
            result.status = "parcial"
            if prior:
                new_records.append({**prior, "status": "failed", "error": error, "last_run_id": run_id})
            else:
                new_records.append(_new_item_record(
                    source_root=source_root, item=item, digest=None, assignment=assignment,
                    destination_relative=None, status="failed", run_id=run_id, error=error,
                ))
            continue

        if prior and prior_hash != digest:
            prior_destination = prior.get("destination_relative_path")
            result.items.append(ItemResult(
                item, assignment, prior_destination, "source_modified",
                "El contenido del origen cambió; se conserva la copia anterior."
                + (f" Error de metadatos: {item.metadata_error}" if item.metadata_error else ""),
            ))
            retained = dict(prior)
            retained.update({"status": "source_modified", "last_observed_sha256": digest,
                             "error": "El contenido del origen cambió; copia anterior conservada.",
                             "last_run_id": run_id})
            new_records.append(retained)
            source_destinations[item.relative_path] = prior_destination
            continue

        if item.relative_path in source_duplicates:
            representative = source_duplicates[item.relative_path]
            target_rel = source_destinations.get(representative)
            if target_rel is None:
                target_rel = desired_relative
            result.items.append(ItemResult(
                item, assignment, target_rel, "duplicates_skipped",
                f"Contenido idéntico al archivo {representative}; no se crea otra copia."
                + (f" Error de metadatos: {item.metadata_error}" if item.metadata_error else ""),
            ))
            source_destinations[item.relative_path] = target_rel
            new_records.append(_new_item_record(
                source_root=source_root, item=item, digest=digest, assignment=assignment,
                destination_relative=target_rel, status="duplicates_skipped", run_id=run_id,
                error=f"Duplicado de {representative}.",
            ))
            continue

        try:
            target = destination / desired_relative
            if prior and prior_hash == digest:
                prior_relative = prior.get("destination_relative_path")
                prior_target = destination / prior_relative if prior_relative else None
                if prior_target and prior_target.is_file() and same_content(item.source_path, prior_target):
                    target = prior_target
                    status = "already_present"
                else:
                    duplicate = find_existing_duplicate(item.source_path, destination)
                    if duplicate:
                        target = duplicate
                        status = "already_present"
                    else:
                        target = copy_without_overwrite(item.source_path, target)
                        status = "copied"
            else:
                duplicate = find_existing_duplicate(item.source_path, destination)
                if duplicate:
                    target = duplicate
                    status = "duplicates_skipped"
                else:
                    target = copy_without_overwrite(item.source_path, target)
                    status = "copied"
            target_rel = target.relative_to(destination).as_posix()
            error = item.metadata_error
            result.items.append(ItemResult(item, assignment, target_rel, status, error))
            source_destinations[item.relative_path] = target_rel
            new_records.append(_new_item_record(
                source_root=source_root, item=item, digest=digest, assignment=assignment,
                destination_relative=target_rel, status=status, run_id=run_id, error=error,
            ))
        except OSError as exc:
            error = f"No se pudo copiar el archivo: {exc}"
            if item.metadata_error:
                error = f"{item.metadata_error}; {error}"
            result.items.append(ItemResult(item, assignment, desired_relative, "failed", error))
            result.status = "parcial"
            new_records.append(_new_item_record(
                source_root=source_root, item=item, digest=digest, assignment=assignment,
                destination_relative=None, status="failed", run_id=run_id, error=error,
            ))

    for record in new_records:
        upsert_item(manifest, record)
    result.finished_at = datetime.now().astimezone().isoformat(timespec="seconds")
    counts = result.counts()
    if result.errors and result.status == "completada":
        result.status = "parcial"
    add_run_record(
        manifest,
        run_id=run_id,
        started_at=result.started_at,
        finished_at=result.finished_at,
        status=result.status,
        counts=counts,
        errors=result.errors,
    )
    try:
        save_manifest(destination, manifest)
    except ManifestError as exc:
        result.status = "parcial"
        result.errors.append(str(exc))
    return result
