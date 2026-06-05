"""
memory.py - Jarvis Conversation Memory
Persists conversation history to memory.json with auto-trim and session tracking.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

from config import MEMORY_FILE, MAX_HISTORY_TURNS


class Memory:
    """Manages persistent conversation history for Jarvis."""

    def __init__(self, filepath: str = MEMORY_FILE):
        self.filepath = str(Path(filepath).resolve())
        self.history: list[dict] = []
        self.session_start: str = datetime.now().isoformat()
        self._dirty: bool = False   # track unsaved changes
        self._load()

    # ─── Load / Save ──────────────────────────────────────────────────────────

    def _load(self) -> None:
        if not os.path.exists(self.filepath):
            return
        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.history = data.get("history", [])
            self._trim()
            print(f"[Memory] Loaded {len(self.history)} messages.")
        except json.JSONDecodeError:
            print(f"[Memory] Corrupted memory file — starting fresh.")
            self.history = []
        except Exception as e:
            print(f"[Memory] Load failed ({e}) — starting fresh.")
            self.history = []

    def save(self) -> None:
        """Persist current history to disk."""
        try:
            payload = {
                "schema_version":  1,
                "last_session":    self.session_start,
                "saved_at":        datetime.now().isoformat(),
                "total_messages":  len(self.history),
                "history":         self.history,
            }
            # Atomic write: write to temp then rename
            tmp = self.filepath + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.filepath)
            self._dirty = False
        except Exception as e:
            print(f"[Memory] Save failed: {e}")

    # ─── Message Management ───────────────────────────────────────────────────

    def add_user_message(self, text: str) -> None:
        self.history.append({
            "role":      "user",
            "content":   text,
            "timestamp": datetime.now().isoformat(),
        })
        self._trim()
        self._dirty = True

    def add_assistant_message(self, text: str) -> None:
        self.history.append({
            "role":      "model",
            "content":   text,
            "timestamp": datetime.now().isoformat(),
        })
        self._trim()
        self.save()   # auto-save after every assistant reply

    def _trim(self) -> None:
        """Keep history within the configured turn limit."""
        cap = MAX_HISTORY_TURNS * 2
        if len(self.history) > cap:
            self.history = self.history[-cap:]

    # ─── Gemini Format ────────────────────────────────────────────────────────

    def get_gemini_history(self) -> list[dict]:
        """Return history formatted for the Gemini chat API."""
        return [
            {"role": msg["role"], "parts": [{"text": msg["content"]}]}
            for msg in self.history
        ]

    # ─── Utilities ────────────────────────────────────────────────────────────

    def clear(self) -> None:
        self.history.clear()
        try:
            if os.path.exists(self.filepath):
                os.remove(self.filepath)
        except Exception as e:
            print(f"[Memory] Could not delete file: {e}")
        print("[Memory] Cleared.")

    def summary(self) -> str:
        turns = len(self.history) // 2
        return f"{turns} conversation turn(s) in memory (max {MAX_HISTORY_TURNS})."

    def last_n_turns(self, n: int = 3) -> list[dict]:
        """Return the last N user/assistant pairs."""
        return self.history[-(n * 2):]
