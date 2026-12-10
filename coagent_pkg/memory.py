"""Small per-workspace notes with session provenance."""
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .store import atomic_text, digest


def project_notes(root: Path, workspace: Path) -> Path:
    return root / digest(str(workspace.resolve()).encode("utf-8"))[:20]


def save(directory: Path, text: str, workspace: Path, session: str, entry_id: str | None = None) -> str:
    if not text.strip() or len(text) > 8000:
        raise ValueError("Заметка должна содержать от 1 до 8000 символов.")
    entry_id = entry_id or uuid.uuid4().hex[:12]
    path = note_path(directory, entry_id)
    if path.exists():
        entry = json.loads(path.read_text(encoding="utf-8"))
    else:
        entry = {"id": entry_id, "workspace": str(workspace), "session": session,
                 "created": datetime.now(timezone.utc).isoformat()}
    entry.update(text=text, updated=datetime.now(timezone.utc).isoformat())
    atomic_text(path, json.dumps(entry, ensure_ascii=False, indent=2))
    return entry_id


def note_path(directory: Path, entry_id: str) -> Path:
    if not re.fullmatch(r"[a-f0-9]{12}", entry_id):
        raise ValueError("Введите ID заметки из /memory.")
    return directory / f"{entry_id}.json"


def find(directory: Path, query: str = "", limit: int = 10) -> list[dict]:
    words = set(re.findall(r"[^\W_]{2,}", query.casefold()))
    matches = []
    for file in directory.glob("*.json"):
        try:
            entry = json.loads(file.read_text(encoding="utf-8"))
            body = entry["text"].casefold()
            score = sum(word in body for word in words)
            if score or not words:
                matches.append((score, entry["updated"], entry))
        except (ValueError, KeyError, OSError, TypeError, AttributeError):
            continue
    matches.sort(key=lambda row: row[:2], reverse=True)
    return [entry for _, _, entry in matches[:limit]]
