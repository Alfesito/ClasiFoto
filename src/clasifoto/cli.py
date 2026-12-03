"""Command-line adapter for ClasiFoto."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from clasifoto.application import run_organization
from clasifoto.manifest_store import ManifestError
from clasifoto.reporting import render_last_report, render_run_report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="clasifoto", description="Organiza una copia local de fotos y vídeos.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    organize = subparsers.add_parser("organize", help="organizar una carpeta de origen en un destino")
    organize.add_argument("source", type=Path, help="carpeta de origen")
    organize.add_argument("destination", type=Path, help="carpeta de destino")
    report = subparsers.add_parser("report", help="consultar el resultado más reciente")
    report.add_argument("destination", type=Path, help="carpeta de destino")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "organize":
        result = run_organization(args.source, args.destination)
        print(render_run_report(result))
        return {"completada": 0, "parcial": 1, "fallida": 2}[result.status]
    try:
        print(render_last_report(args.destination))
        return 0
    except (OSError, ValueError, ManifestError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
