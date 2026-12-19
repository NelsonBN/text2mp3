"""Find input files and map them to output paths."""
import os
from pathlib import Path


def find_files(in_dir: Path, extension: str, recursive: bool) -> list[Path]:
    """Files whose name ends with `extension` (case-insensitive). Hidden entries
    and symlinks are skipped. Result is sorted for deterministic order."""
    ext = extension.lower()
    found: list[Path] = []
    for root, dirs, files in os.walk(in_dir, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".")) if recursive else []
        for name in sorted(files):
            if name.startswith(".") or len(name) <= len(ext) or not name.lower().endswith(ext):
                continue
            path = Path(root) / name
            if not path.is_symlink():
                found.append(path)
    return sorted(found, key=lambda p: p.as_posix())  # plain string order on every OS


def output_path(in_dir: Path, out_dir: Path, source: Path, extension: str) -> Path:
    rel = source.relative_to(in_dir)
    return out_dir / rel.parent / (rel.name[: -len(extension)] + ".mp3")


def is_up_to_date(source: Path, target: Path) -> bool:
    return target.is_file() and target.stat().st_mtime >= source.stat().st_mtime
