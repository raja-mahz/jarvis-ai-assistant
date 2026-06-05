"""
jarvis.py - Jarvis Core AI Engine
Interfaces with Gemini API, streams responses, executes tools.
"""

import json
import re
import time
from typing import Optional

import warnings
warnings.filterwarnings("ignore")
import google.generativeai as genai

from config import (
    GEMINI_API_KEY, GEMINI_MODEL, SYSTEM_PROMPT,
    ASSISTANT_NAME, USER_NAME,
)
from memory import Memory
from tools import dispatch_tool

# ANSI colours used for terminal output
_C = {
    "reset":  "\033[0m",
    "green":  "\033[92m",
    "cyan":   "\033[96m",
    "yellow": "\033[93m",
    "gray":   "\033[90m",
    "bold":   "\033[1m",
}

# How many times to retry on transient API errors
_MAX_RETRIES = 3
_RETRY_DELAY = 2.0   # seconds (doubles each retry)


class Jarvis:
    """Core Jarvis assistant — interfaces with Gemini and orchestrates tools."""

    def __init__(self, memory: Memory):
        self.memory = memory
        self.model: Optional[genai.GenerativeModel] = None
        self._init_gemini()

    # ─── Init ─────────────────────────────────────────────────────────────────

    def _init_gemini(self) -> None:
        """Configure and initialise the Gemini generative model."""
        genai.configure(api_key=GEMINI_API_KEY)

        generation_config = genai.GenerationConfig(
            temperature=0.7,
            top_p=0.95,
            top_k=40,
            max_output_tokens=2048,
        )

        safety_settings = [
            {"category": "HARM_CATEGORY_HARASSMENT",        "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_HATE_SPEECH",       "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
            {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_MEDIUM_AND_ABOVE"},
        ]

        try:
            self.model = genai.GenerativeModel(
                model_name=GEMINI_MODEL,
                generation_config=generation_config,
                safety_settings=safety_settings,
                system_instruction=SYSTEM_PROMPT,
            )
            print(f"[Jarvis] Gemini '{GEMINI_MODEL}' ready.")
        except Exception as e:
            raise RuntimeError(
                f"Failed to initialise Gemini: {e}\n"
                "Check your GEMINI_API_KEY in .env"
            ) from e

    # ─── Public API ───────────────────────────────────────────────────────────

    def process(self, user_input: str) -> tuple[str, bool]:
        """
        Main entry point. Returns (response_text, was_streamed).
        was_streamed=True  → text already printed to terminal by streaming.
        was_streamed=False → caller must print the text.
        """
        user_input = user_input.strip()
        if not user_input:
            return "I didn't catch that — could you repeat?", False

        # Built-in commands that skip the AI entirely
        meta = self._handle_meta_commands(user_input)
        if meta is not None:
            return meta, False

        self.memory.add_user_message(user_input)

        raw_text, has_tool = self._call_gemini_with_retry(user_input)
        if raw_text is None:
            # Error string already returned by helper
            return has_tool, False   # has_tool holds the error string here

        final_text = self._process_tool_blocks(raw_text)
        self.memory.add_assistant_message(final_text)

        # If there were tools, the streamed text is now stale — reprint
        return final_text, not has_tool

    # ─── Gemini Call ──────────────────────────────────────────────────────────

    def _call_gemini_with_retry(self, user_input: str) -> tuple[Optional[str], bool]:
        """
        Stream a message to Gemini with exponential-backoff retry.
        Returns (raw_text, has_tool) on success, or (None, error_str) on failure.
        """
        delay = _RETRY_DELAY
        last_error = None

        for attempt in range(1, _MAX_RETRIES + 1):
            try:
                return self._stream_response(user_input)
            except Exception as e:
                last_error = e
                err_lower = str(e).lower()

                # Don't retry auth/safety errors — they won't self-heal
                if any(k in err_lower for k in ("api_key", "invalid", "authentication", "safety", "blocked")):
                    break

                if attempt < _MAX_RETRIES:
                    print(f"\n{_C['yellow']}[Jarvis] Transient error, retrying in {delay:.0f}s "
                          f"(attempt {attempt}/{_MAX_RETRIES})...{_C['reset']}")
                    time.sleep(delay)
                    delay *= 2

        print()  # ensure clean newline
        return None, self._friendly_error(last_error)

    def _stream_response(self, user_input: str) -> tuple[str, bool]:
        """
        Open a streaming chat and collect the full response.
        Prints non-tool text chunks to the terminal in real time.
        Returns (raw_text, has_tool).
        """
        history = self.memory.get_gemini_history()
        prior_history = history[:-1] if history else []
        chat = self.model.start_chat(history=prior_history)

        raw_text = ""
        has_tool = False
        tool_detected_at = -1

        # Print the [Jarvis] prefix before first chunk
        print(f"\n{_C['green']}[{ASSISTANT_NAME}]{_C['reset']} ", end="", flush=True)

        for chunk in chat.send_message(user_input, stream=True):
            chunk_text = chunk.text or ""
            raw_text += chunk_text

            # Detect the moment a tool block starts so we stop streaming visible text
            if not has_tool and "```tool" in raw_text:
                has_tool = True
                tool_detected_at = len(raw_text)

            if not has_tool:
                print(chunk_text, end="", flush=True)

        print()  # newline after streamed content
        return raw_text, has_tool

    # ─── Tool Processing ──────────────────────────────────────────────────────

    def _process_tool_blocks(self, raw_text: str) -> str:
        """
        Find all ```tool ... ``` blocks, execute them, and replace with results.
        """
        pattern = re.compile(r'```tool\s*\n(.*?)\n?```', re.DOTALL | re.IGNORECASE)
        matches = list(pattern.finditer(raw_text))

        if not matches:
            return raw_text.strip()

        result = raw_text
        for match in matches:
            tool_result = self._run_one_tool(match.group(1).strip())
            result = result.replace(match.group(0), f"[Tool result: {tool_result}]", 1)

        return result.strip()

    def _run_one_tool(self, block: str) -> str:
        """Parse and execute a single JSON tool block."""
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            return f"Could not parse tool JSON: {block[:80]}"

        tool_name = data.get("tool", "").strip()
        args = data.get("args", {})

        if not tool_name:
            return "Tool call missing 'tool' field."
        if not isinstance(args, dict):
            args = {}

        # Pretty console log
        args_display = ", ".join(f"{k}={repr(v)[:40]}" for k, v in args.items())
        print(f"{_C['cyan']}[Tool]{_C['reset']} {tool_name}({args_display})")

        result = dispatch_tool(tool_name, args)

        # Truncate very long results for display only
        display = result if len(result) < 120 else result[:120] + "..."
        print(f"{_C['gray']}  → {display}{_C['reset']}")

        return result

    # ─── Meta Commands ────────────────────────────────────────────────────────

    def _handle_meta_commands(self, user_input: str) -> Optional[str]:
        """Handle built-in commands that don't need the AI."""
        cmd = user_input.lower().strip()

        if cmd in ("clear history", "forget everything", "clear memory", "reset"):
            self.memory.clear()
            return "Memory cleared — I've forgotten our previous conversations."

        if cmd in ("memory status", "how much do you remember", "memory"):
            return self.memory.summary()

        if cmd in ("help", "what can you do", "capabilities", "commands"):
            return self._help_text()

        return None

    @staticmethod
    def _help_text() -> str:
        return (
            f"I'm {ASSISTANT_NAME}, your AI laptop assistant! Here's what I can do:\n\n"
            "  🖥️  Open / close apps  — \"Open Firefox\", \"Close Discord\"\n"
            "  ⌨️  Type text          — \"Type Hello World in the editor\"\n"
            "  🔍 Web search         — \"Search for Python tutorials\"\n"
            "  📄 File ops           — \"Create notes.txt\", \"Read ~/todo.txt\", \"List ~/Downloads\"\n"
            "  📸 Screenshot         — \"Take a screenshot\"\n"
            "  🌤️  Weather            — \"What's the weather in Karachi?\"\n"
            "  ⏰ Reminders          — \"Remind me in 20 minutes to drink water\"\n"
            "  🔊 Volume             — \"Turn up the volume\", \"Mute audio\", \"Set volume to 50\"\n"
            "  📋 Clipboard          — \"What's in my clipboard?\", \"Copy this to clipboard: ...\"\n"
            "  💻 Terminal           — \"Run ls -la\", \"Show disk usage\"\n"
            "  📊 System info        — \"What's my CPU usage?\", \"Show system stats\"\n\n"
            "  Meta commands:\n"
            "    help / clear history / memory status / exit"
        )

    # ─── Error Handling ───────────────────────────────────────────────────────

    @staticmethod
    def _friendly_error(error: Exception) -> str:
        """Translate API exceptions into human-readable messages."""
        if error is None:
            return "An unknown error occurred."
        s = str(error).lower()
        if "api_key" in s or "invalid" in s or "authentication" in s:
            return "API key issue — check GEMINI_API_KEY in your .env file."
        if "quota" in s or "rate" in s or "429" in s:
            return "Rate limit hit. Wait a moment and try again."
        if "network" in s or "connection" in s or "timeout" in s:
            return "Can't reach Gemini API — check your internet connection."
        if "safety" in s or "blocked" in s:
            return "Request blocked by safety filter. Try rephrasing."
        if "503" in s or "overloaded" in s:
            return "Gemini API is overloaded. Try again in a few seconds."
        return f"Unexpected error: {error}"
