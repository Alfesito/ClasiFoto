from datetime import datetime
from pathlib import Path

from clasifoto.models import MediaItem


_DEFAULT_TAGS = object()


class StaticReader:
    def __init__(self, tags=_DEFAULT_TAGS, error=None):
        self.tags = {"EXIF:DateTimeOriginal": "2024:05:18 11:10:23"} if tags is _DEFAULT_TAGS else tags
        self.error = error

    def read(self, path):
        return self.tags, self.error


def make_item(root: Path, relative: str, captured_at: datetime | None, *, has_time=True, kind="image") -> MediaItem:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(b"synthetic:" + relative.encode("utf-8"))
    return MediaItem(path, relative, kind, captured_at, "original_metadata" if captured_at else "unknown", has_time)
