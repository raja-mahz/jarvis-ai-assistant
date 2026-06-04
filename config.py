"""
config.py - Jarvis AI Assistant Configuration
Reads all settings and API keys from environment / .env file
"""

import os
from dotenv import load_dotenv

# Load .env file from project root
load_dotenv()

# ─── Gemini API ────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.5-flash"

# ─── Assistant Identity ────────────────────────────────────────────────────────
ASSISTANT_NAME = "Jarvis"
USER_NAME = os.getenv("USER_NAME", "Sir")

# ─── Voice Settings ────────────────────────────────────────────────────────────
VOICE_ENABLED = True                  # Will be auto-disabled if mic not found
TTS_RATE = 175                        # Words per minute for text-to-speech
TTS_VOLUME = 1.0                      # 0.0 to 1.0
TTS_VOICE_INDEX = 0                   # 0 = first available voice

# Speech recognition settings
MIC_TIMEOUT = 5                       # Seconds to wait for speech to start
MIC_PHRASE_LIMIT = 15                 # Max seconds per phrase
ENERGY_THRESHOLD = 300                # Mic sensitivity (lower = more sensitive)

# ─── Memory ────────────────────────────────────────────────────────────────────
MEMORY_FILE = "memory.json"
MAX_HISTORY_TURNS = 20                # How many conversation turns to keep

# ─── Tools ─────────────────────────────────────────────────────────────────────
SCREENSHOT_DIR = os.path.expanduser("~/Pictures/Jarvis")
DEFAULT_BROWSER = "xdg-open"          # Linux default browser opener
WEATHER_API_URL = "https://wttr.in"   # Free, no API key needed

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
- control_volume(action, level): Control system volume (up/down/mute/set)
- read_clipboard(): Read current clipboard contents
- run_command(command): Execute a terminal command

When the user asks you to do something, respond in a natural, conversational tone.
If you need to use a tool, include it in your response as a JSON block like this:
```tool
{{"tool": "tool_name", "args": {{"param1": "value1", "param2": "value2"}}}}
```

You can chain multiple tools in one response if needed.
Always confirm what you did after executing a tool.
Be concise but friendly. Address {USER_NAME} occasionally.
If a task is unclear, ask for clarification.
Never make up information — if you don't know something, say so honestly."""


def validate_config() -> tuple[bool, str]:
    """Validate that required configuration is present."""
    if not GEMINI_API_KEY:
        return False, (
            "GEMINI_API_KEY is not set. "
            "Please add it to your .env file:\n  GEMINI_API_KEY=your_key_here\n"
            "Get a free key at: https://aistudio.google.com/app/apikey"
        )
    return True, "Configuration valid."
