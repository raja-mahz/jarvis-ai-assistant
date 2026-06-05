"""
config.py - Jarvis AI Assistant Configuration
All settings loaded from environment / .env file with validation.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from the directory this file lives in
load_dotenv(dotenv_path=Path(__file__).parent / ".env")

# ─── Gemini API ────────────────────────────────────────────────────────────────
GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL:   str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# ─── Assistant Identity ────────────────────────────────────────────────────────
ASSISTANT_NAME: str = os.getenv("ASSISTANT_NAME", "Jarvis")
USER_NAME:      str = os.getenv("USER_NAME", "Sir")

# ─── Voice Settings ────────────────────────────────────────────────────────────
TTS_RATE:        int   = int(os.getenv("TTS_RATE", "175"))
TTS_VOLUME:      float = float(os.getenv("TTS_VOLUME", "1.0"))
TTS_VOICE_INDEX: int   = int(os.getenv("TTS_VOICE_INDEX", "0"))

MIC_TIMEOUT:      int = int(os.getenv("MIC_TIMEOUT", "5"))
MIC_PHRASE_LIMIT: int = int(os.getenv("MIC_PHRASE_LIMIT", "15"))
ENERGY_THRESHOLD: int = int(os.getenv("ENERGY_THRESHOLD", "300"))

# ─── Memory ────────────────────────────────────────────────────────────────────
MEMORY_FILE:       str = os.getenv("MEMORY_FILE", "memory.json")
MAX_HISTORY_TURNS: int = int(os.getenv("MAX_HISTORY_TURNS", "20"))

# ─── Tools ─────────────────────────────────────────────────────────────────────
SCREENSHOT_DIR: str = os.path.expanduser(
    os.getenv("SCREENSHOT_DIR", "~/Pictures/Jarvis")
)
WEATHER_API_URL: str = os.getenv("WEATHER_API_URL", "https://wttr.in")

# ─── System Prompt ─────────────────────────────────────────────────────────────
SYSTEM_PROMPT = f"""You are {ASSISTANT_NAME}, a highly intelligent AI assistant running on Ubuntu Linux.
You help {USER_NAME} automate laptop tasks through natural conversation.

Your capabilities (tools available):
- open_app(app_name): Open any application (browser, terminal, files, etc.)
- type_text(text): Type text into the currently focused window
- search_web(query): Open a web search in the browser
- create_file(filename, content): Create a file with given content
- take_screenshot(): Take a screenshot and save it
- get_weather(city): Get current weather for a city
- set_reminder(message, minutes): Set a reminder for X minutes from now
- control_volume(action, level): Control system volume (up/down/mute/set/get)
- read_clipboard(): Read current clipboard contents
- write_clipboard(text): Write text to clipboard
- run_command(command): Execute a safe terminal command

When the user asks you to do something, respond in a natural, conversational tone.
If you need to use a tool, include it in your response as a JSON block like this:
```tool
{{"tool": "tool_name", "args": {{"param1": "value1", "param2": "value2"}}}}
```

Rules:
- You can chain multiple tool blocks in one response if needed.
- Always confirm what you did after executing a tool.
- Be concise but friendly. Address {USER_NAME} occasionally (not every message).
- If a task is unclear, ask for clarification before acting.
- Never make up information — if you don't know something, say so honestly.
- For run_command, only use safe read-only or harmless commands unless explicitly asked.
- Never expose raw tool JSON in your spoken/visible reply — only the confirmation sentence."""


def validate_config() -> tuple[bool, str]:
    """Validate that required configuration is present and sane."""
    if not GEMINI_API_KEY:
        return False, (
            "GEMINI_API_KEY is not set.\n"
            "Add it to your .env file:  GEMINI_API_KEY=your_key_here\n"
            "Get a free key at: https://aistudio.google.com/app/apikey"
        )
    if len(GEMINI_API_KEY) < 20:
        return False, "GEMINI_API_KEY looks invalid (too short). Check your .env file."
    return True, "Configuration valid."
