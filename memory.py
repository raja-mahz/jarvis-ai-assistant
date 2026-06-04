"""
memory.py - Jarvis Conversation Memory
Saves and loads conversation history to/from memory.json
"""

import json
import os
from datetime import datetime
from typing import Optional

from config import MEMORY_FILE, MAX_HISTORY_TURNS


class Memory:
    """Manages persistent conversation history for Jarvis."""

    def __init__(self, filepath: str = MEMORY_FILE):
        self.filepath = filepath
        self.history: list[dict] = []
        self.session_start = datetime.now().isoformat()
        self._load()

    # ─── Load / Save ──────────────────────────────────────────────────────────

    def _load(self) -> None:
        """Load conversation history from disk."""
        if not os.path.exists(self.filepath):
            self.history = []
            return

        try:
            with open(self.filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.history = data.get("history", [])
            # Keep only the most recent turns to avoid unbounded growth
            self.history = self.history[-(MAX_HISTORY_TURNS * 2):]
            print(f"[Memory] Loaded {len(self.history)} messages from {self.filepath}")
        except json.JSONDecodeError:
            print(f"[Memory] Warning: {self.filepath} is corrupted. Starting fresh.")
            self.history = []
        except Exception as e:
            print(f"[Memory] Warning: Could not load memory — {e}. Starting fresh.")
            self.history = []

    def save(self) -> None:
        """Save conversation history to disk."""
        try:
            data = {
                "last_session": self.session_start,
                "saved_at": datetime.now().isoformat(),
                "total_messages": len(self.history),
                "history": self.history,
            }
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[Memory] Warning: Could not save memory — {e}")

    # ─── History Management ───────────────────────────────────────────────────

    def add_user_message(self, text: str) -> None:
        """Append a user message to history."""
        self.history.append({
            "role": "user",
            "content": text,
            "timestamp": datetime.now().isoformat(),
        })
        self._trim()

    def add_assistant_message(self, text: str) -> None:
        """Append an assistant message to history."""
        self.history.append({
            "role": "model",
            "content": text,
            "timestamp": datetime.now().isoformat(),
        })
        self._trim()
        self.save()

    def _trim(self) -> None:
        """Keep history within MAX_HISTORY_TURNS limit."""
        max_msgs = MAX_HISTORY_TURNS * 2  # user + assistant pairs
        if len(self.history) > max_msgs:
            self.history = self.history[-max_msgs:]

    def get_gemini_history(self) -> list[dict]:
        """
        Return history formatted for the Gemini API.
        Gemini expects: [{"role": "user"|"model", "parts": [{"text": "..."}]}]
        """
        formatted = []
        for msg in self.history:
            formatted.append({
                "role": msg["role"],
                "parts": [{"text": msg["content"]}],
            })
        return formatted

    def clear(self) -> None:
        """Clear all conversation history."""
        self.history = []
        if os.path.exists(self.filepath):
            try:
                os.remove(self.filepath)
            except Exception as e:
                print(f"[Memory] Warning: Could not delete memory file — {e}")
        print("[Memory] Conversation history cleared.")

    def summary(self) -> str:
        """Return a short summary of current memory state."""
        turns = len(self.history) // 2
        return f"{turns} conversation turns in memory (max {MAX_HISTORY_TURNS})."
