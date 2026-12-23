"""Single place for checking that a client-supplied path is safe to touch."""

from pathlib import Path
from typing import Iterable, Optional

from fastapi import HTTPException

from . import config


def resolve_allowed(
    path: str,
    *,
    must_exist: bool = True,
    suffixes: Optional[Iterable[str]] = None,
) -> Path:
    """Resolve ``path`` and make sure it lies inside one of the data roots.

    Relative paths are tried against each data root in turn. Symlinks are
    resolved before the check, so a link pointing outside the roots is refused.
    Raises HTTPException 403 (outside roots / wrong file type) or 404.
    """
    roots = [r.resolve() for r in config.data_roots()]
    raw = Path(path).expanduser()
    candidates = [raw] if raw.is_absolute() else [root / raw for root in roots]

    for candidate in candidates:
        resolved = candidate.resolve()
        if not any(resolved == root or resolved.is_relative_to(root) for root in roots):
            continue
        if suffixes is not None and resolved.suffix.lower() not in {s.lower() for s in suffixes}:
            raise HTTPException(status_code=403, detail=f"File type '{resolved.suffix}' is not allowed here")
        if must_exist and not resolved.exists():
            raise HTTPException(status_code=404, detail="File not found")
        return resolved

    raise HTTPException(status_code=403, detail="Access denied: path is outside the configured data folders")


def is_allowed(path: str) -> bool:
    try:
        resolve_allowed(path, must_exist=False)
        return True
    except HTTPException:
        return False
