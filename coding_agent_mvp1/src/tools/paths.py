from pathlib import Path
from fnmatch import fnmatch
from config.config import get_work_dir

# Matched against the file name only, so they apply in any folder
BLOCKED_NAME_PATTERNS = [
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "*.secret",
    "*.log",
    "id_rsa*",
    "id_ed25519*",
]

# Blocked if they appear anywhere in the path
BLOCKED_DIRS = {".git"}


def normalize_path(path: str) -> str:
    normalized = Path(path).as_posix()
    if normalized.startswith("./"):
        normalized = normalized[2:]
    return normalized


def is_blocked_path(path: str | Path) -> bool:
    p = Path(normalize_path(str(path)))
    if any(part in BLOCKED_DIRS for part in p.parts):
        return True
    return any(fnmatch(p.name, pattern) for pattern in BLOCKED_NAME_PATTERNS)


def resolve_work_path(path: str) -> Path:
    work_dir = get_work_dir().resolve()
    work_dir.mkdir(parents=True, exist_ok=True)

    candidate = (work_dir / path).resolve()
    try:
        candidate.relative_to(work_dir)
    except ValueError as e:
        raise ValueError(f"Path escapes working dir: {path}") from e

    # Check the resolved path too, so a symlink like notes.txt -> .env is caught
    if is_blocked_path(path) or is_blocked_path(candidate.relative_to(work_dir)):
        raise PermissionError(f"Access to this path is blocked: {path}")

    return candidate