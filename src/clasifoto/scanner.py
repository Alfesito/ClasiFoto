"""Safe source scanning and path preflight."""

from __future__ import annotations

import os
from pathlib import Path

from clasifoto.models import ScanResult


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".mp4"}


class PathValidationError(ValueError):
    """Raised when source or destination paths are unsafe or unusable."""


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def validate_paths(source: Path, destination: Path) -> tuple[Path, Path]:
    source = source.expanduser()
    destination = destination.expanduser()
    if source.is_symlink() or destination.is_symlink():
        raise PathValidationError("El origen y el destino no pueden ser enlaces simbólicos.")
    source = source.resolve(strict=False)
    destination = destination.resolve(strict=False)
    if source == destination or _is_within(source, destination) or _is_within(destination, source):
        raise PathValidationError("El origen y el destino no pueden coincidir ni estar anidados.")
    if not source.exists() or not source.is_dir():
        raise PathValidationError("El origen debe existir y ser una carpeta.")
    if not os.access(source, os.R_OK | os.X_OK):
        raise PathValidationError("No se puede leer la carpeta de origen.")
    if destination.exists():
        if not destination.is_dir():
            raise PathValidationError("El destino existente no es una carpeta.")
        if not os.access(destination, os.W_OK | os.X_OK):
            raise PathValidationError("No se puede escribir en la carpeta de destino.")
    else:
        parent = destination.parent
        if not parent.exists() or not parent.is_dir():
            raise PathValidationError("La carpeta contenedora del destino no existe.")
        if not os.access(parent, os.W_OK | os.X_OK):
            raise PathValidationError("No se puede crear el destino en su carpeta contenedora.")
    return source, destination


def scan_source(source: Path, destination: Path) -> ScanResult:
    """Return supported media paths, skipping symlinks and counting other files."""
    found: list[Path] = []
    ignored = 0
    errors: list[str] = []

    def on_error(error: OSError) -> None:
        errors.append(str(error))

    for root, dirs, files in os.walk(source, followlinks=False, onerror=on_error):
        root_path = Path(root)
        dirs[:] = [name for name in dirs if not (root_path / name).is_symlink()]
        if root_path == destination or _is_within(root_path, destination):
            dirs[:] = []
            continue
        for name in files:
            path = root_path / name
            if path.is_symlink():
                continue
            if path.suffix.lower() in SUPPORTED_EXTENSIONS:
                found.append(path)
            else:
                ignored += 1
    found.sort(key=lambda path: path.relative_to(source).as_posix().casefold())
    return ScanResult(tuple(found), ignored, tuple(errors))
