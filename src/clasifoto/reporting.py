"""Spanish human-readable reports for CLI output and stored runs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from clasifoto.manifest_store import load_manifest
from clasifoto.models import RunResult


STATUS_LABELS = {
    "copied": "copiado",
    "already_present": "ya existente",
    "duplicates_skipped": "duplicado omitido",
    "source_modified": "origen modificado; copia anterior conservada",
    "failed": "fallido",
}


def render_run_report(result: RunResult) -> str:
    counts = result.counts()
    lines = [
        f"Estado: {result.status}",
        f"Copiados: {counts['copied']}",
        f"Ya existentes: {counts['already_present']}",
        f"Duplicados omitidos: {counts['duplicates_skipped']}",
        f"Orígenes modificados: {counts['source_modified']}",
        f"Formatos ignorados: {counts['ignored_unsupported']}",
        f"Errores de metadatos: {counts['metadata_errors']}",
        f"Errores de manifiesto: {counts['manifest_errors']}",
        f"Fallidos: {counts['failed']}",
    ]
    for item_result in result.items:
        label = STATUS_LABELS.get(item_result.status, item_result.status)
        destination = item_result.destination_relative_path or "(sin destino)"
        date_source = item_result.item.date_source
        line = (
            f"- {label}: {item_result.item.relative_path} -> {destination}; "
            f"{item_result.assignment.reason}; fecha: {date_source}"
        )
        if item_result.error:
            line += f"; error: {item_result.error}"
        lines.append(line)
    for error in result.errors:
        lines.append(f"- Error de ejecución: {error}")
    return "\n".join(lines)


def render_last_report(destination: Path) -> str:
    manifest, exists = load_manifest(destination)
    if not exists or not manifest["runs"]:
        raise ValueError("No hay resultados previos en el destino.")
    run = manifest["runs"][-1]
    run_id = run.get("run_id")
    counts = run.get("counts", {})
    lines = [
        f"Última ejecución: {run_id}",
        f"Finalizada: {run.get('finished_at', 'desconocido')}",
        f"Estado: {run.get('status', 'desconocido')}",
    ]
    for key, value in counts.items():
        lines.append(f"{key}: {value}")
    for entry in manifest["items"]:
        if entry.get("last_run_id") != run_id:
            continue
        status = STATUS_LABELS.get(entry.get("status", ""), entry.get("status", "desconocido"))
        lines.append(
            f"- {status}: {entry.get('source_relative_path', '?')} -> "
            f"{entry.get('destination_relative_path') or '(sin destino)'}; "
            f"{entry.get('reason', 'sin explicación')}; "
            f"fecha: {entry.get('date_source', 'desconocida')}"
        )
        if entry.get("error"):
            lines.append(f"  Error: {entry['error']}")
    return "\n".join(lines)
