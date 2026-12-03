"""Atomic, local JSON manifest persistence."""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any


MANIFEST_NAME = ".clasifoto-manifest.json"
SCHEMA_VERSION = 1


class ManifestError(ValueError):
    """Raised when a manifest is invalid or cannot be safely updated."""


def manifest_path(destination: Path) -> Path:
    return destination / MANIFEST_NAME


def empty_manifest() -> dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "items": [], "runs": []}


def validate_manifest(data: object) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ManifestError("El manifiesto debe ser un objeto JSON.")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise ManifestError("La versión del manifiesto no es compatible.")
    if not isinstance(data.get("items"), list) or not isinstance(data.get("runs"), list):
        raise ManifestError("El manifiesto debe incluir listas de elementos y ejecuciones.")
    if not all(isinstance(item, dict) for item in data["items"] + data["runs"]):
        raise ManifestError("El manifiesto contiene registros inválidos.")
    return data


def load_manifest(destination: Path) -> tuple[dict[str, Any], bool]:
    path = manifest_path(destination)
    if not path.exists():
        return empty_manifest(), False
    if path.is_symlink() or not path.is_file():
        raise ManifestError("El manifiesto existente no es un archivo regular seguro.")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ManifestError(f"No se puede leer el manifiesto: {exc}") from exc
    return validate_manifest(data), True


def save_manifest(destination: Path, data: dict[str, Any]) -> None:
    validate_manifest(data)
    target = manifest_path(destination)
    if target.is_symlink():
        raise ManifestError("No se actualizará un manifiesto que sea enlace simbólico.")
    temp_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination,
            prefix=".clasifoto-manifest-",
            suffix=".tmp",
            delete=False,
        ) as temp:
            temp_name = temp.name
            json.dump(data, temp, ensure_ascii=False, indent=2, sort_keys=True)
            temp.write("\n")
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp_name, target)
    except (OSError, TypeError, ValueError) as exc:
        if temp_name:
            try:
                Path(temp_name).unlink(missing_ok=True)
            except OSError:
                pass
        raise ManifestError(f"No se pudo actualizar el manifiesto: {exc}") from exc


def add_run_record(
    manifest: dict[str, Any], *, run_id: str, started_at: str, finished_at: str,
    status: str, counts: dict[str, int], errors: list[str] | None = None,
) -> None:
    manifest["runs"].append({
        "run_id": run_id,
        "started_at": started_at,
        "finished_at": finished_at,
        "status": status,
        "counts": counts,
        "errors": errors or [],
    })


def upsert_item(manifest: dict[str, Any], item: dict[str, Any]) -> None:
    key = (item.get("source_root"), item.get("source_relative_path"))
    for index, previous in enumerate(manifest["items"]):
        if (previous.get("source_root"), previous.get("source_relative_path")) == key:
            manifest["items"][index] = item
            return
    manifest["items"].append(item)
