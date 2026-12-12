"""In-memory and JSON-persisted generation history for ContentForge."""

import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


class ContentHistory:
    """Stores generated content (type, topic, output, timestamp) and persists to JSON."""

    def __init__(self, filepath: str = "history.json") -> None:
        self.filepath = Path(filepath)
        self.entries: List[Dict[str, str]] = []
        self.load()

    def add(self, content_type: str, topic: str, output: str) -> Dict[str, str]:
        """Store a new generated entry in memory."""
        entry = {
            "type": content_type,
            "topic": topic,
            "output": output,
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        self.entries.append(entry)
        return entry

    def recent(self, limit: int = 10) -> List[Dict[str, str]]:
        """Return up to the last `limit` history entries."""
        return self.entries[-limit:]

    def last(self) -> Optional[Dict[str, str]]:
        """Return the most recent entry, or None if history is empty."""
        return self.entries[-1] if self.entries else None

    def load(self) -> None:
        """Load saved entries from history.json if present."""
        if not self.filepath.exists():
            self.entries = []
            return

        try:
            raw = self.filepath.read_text(encoding="utf-8").strip()
            if not raw:
                self.entries = []
                return
            data = json.loads(raw)
            if isinstance(data, list):
                self.entries = [item for item in data if isinstance(item, dict)]
            else:
                self.entries = []
        except (json.JSONDecodeError, OSError) as err:
            print(f"Warning: couldn't read {self.filepath.name} ({err}). Starting fresh.")
            self.entries = []

    def save(self) -> None:
        """Persist current entries to history.json."""
        try:
            self.filepath.write_text(
                json.dumps(self.entries, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except OSError as err:
            print(f"Warning: couldn't save history to {self.filepath.name}: {err}")