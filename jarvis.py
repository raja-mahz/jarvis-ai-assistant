"""
jarvis.py - Jarvis Core AI Engine
Sends commands to Gemini API, parses responses, and routes tool calls.
"""

import json
import re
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


class Jarvis:
    """Core Jarvis assistant — interfaces with Gemini and orchestrates tools."""

    def __init__(self, memory: Memory):
        self.memory = memory
        self.model = None
        self._init_gemini()

    # ─── Init ─────────────────────────────────────────────────────────────────

    def _init_gemini(self) -> None:
        """Configure and initialize the Gemini generative model."""
        try:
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

            self.model = genai.GenerativeModel(
                model_name=GEMINI_MODEL,
                generation_config=generation_config,
                safety_settings=safety_settings,
                system_instruction=SYSTEM_PROMPT,
            )
            print(f"[Jarvis] Gemini model '{GEMINI_MODEL}' initialized.")

        except Exception as e:
            raise RuntimeError(
                f"Failed to initialize Gemini API: {e}\n"
                "Please check your GEMINI_API_KEY in the .env file."
            ) from e

    # ─── Process Input ────────────────────────────────────────────────────────

    def process(self, user_input: str) -> str:
        """
        Main entry point: takes user input, queries Gemini, executes any tools,
        and returns the final response string.
        
        Args:
            user_input: The user's message or command.
        Returns:
            Jarvis's final response text.
        """
        if not user_input.strip():
            return "I didn't catch that. Could you please repeat?"

        # Handle built-in meta-commands without calling Gemini
        meta = self._handle_meta_commands(user_input)
        if meta is not None:
            return meta

        # Add user message to memory
        self.memory.add_user_message(user_input)

        # Build chat and send message
        try:
            history = self.memory.get_gemini_history()
            # History for Gemini should be everything EXCEPT the last user message
            # (we send that as the new message)
            prior_history = history[:-1] if history else []

            chat = self.model.start_chat(history=prior_history)
            response = chat.send_message(user_input)
            raw_text = response.text

        except Exception as e:
            error_msg = self._handle_api_error(e)
            return error_msg

        # Parse and execute any tool calls embedded in the response
        final_text = self._process_response(raw_text)

        # Save assistant response to memory
        self.memory.add_assistant_message(final_text)

        return final_text

    # ─── Response Processing ──────────────────────────────────────────────────

    def _process_response(self, raw_text: str) -> str:
        """
        Parse Gemini's response, extract tool blocks, execute them,
        and replace the blocks with their results.
        
        Args:
            raw_text: Raw response text from Gemini.
        Returns:
            Final response with tool results injected.
        """
        # Find all ```tool ... ``` blocks
        tool_pattern = re.compile(r'```tool\s*\n(.*?)\n?```', re.DOTALL | re.IGNORECASE)
        matches = list(tool_pattern.finditer(raw_text))

        if not matches:
            return raw_text.strip()

        result_text = raw_text

        for match in matches:
            block_content = match.group(1).strip()
            tool_result = self._execute_tool_block(block_content)

            # Replace the tool block with its result
            replacement = f"[Tool result: {tool_result}]"
            result_text = result_text.replace(match.group(0), replacement, 1)

        return result_text.strip()

    def _execute_tool_block(self, block_content: str) -> str:
        """
        Parse a JSON tool invocation and dispatch it.
        
        Args:
            block_content: JSON string like {"tool": "...", "args": {...}}
        Returns:
            Result string from the tool.
        """
        try:
            data = json.loads(block_content)
        except json.JSONDecodeError:
            # Try to extract tool name/args even if JSON is malformed
            return f"Error: Could not parse tool call JSON: {block_content[:100]}"

        tool_name = data.get("tool", "").strip()
        args = data.get("args", {})

        if not tool_name:
            return "Error: Tool call missing 'tool' field."

        if not isinstance(args, dict):
            args = {}

        print(f"[Tool] Calling: {tool_name}({args})")
        result = dispatch_tool(tool_name, args)
        print(f"[Tool] Result: {result}")
        return result

    # ─── Meta Commands ────────────────────────────────────────────────────────

    def _handle_meta_commands(self, user_input: str) -> Optional[str]:
        """
        Handle built-in commands that don't need Gemini.
        
        Args:
            user_input: Raw user input.
        Returns:
            Response string if handled, None if should go to Gemini.
        """
        cmd = user_input.lower().strip()

        if cmd in ("clear history", "forget everything", "clear memory"):
            self.memory.clear()
            return "Memory cleared. I've forgotten our previous conversations."

        if cmd in ("memory status", "how much do you remember", "history"):
            return self.memory.summary()

        if cmd in ("help", "what can you do", "capabilities"):
            return self._help_text()

        return None

    @staticmethod
    def _help_text() -> str:
        return f"""I'm {ASSISTANT_NAME}, your AI laptop assistant! Here's what I can do:

📱 **App Control**    — "Open Firefox", "Launch the terminal"
⌨️  **Type Text**      — "Type 'Hello World' in the editor"
🔍 **Web Search**     — "Search for Python tutorials"
📄 **File Creation**  — "Create a file called notes.txt with my shopping list"
📸 **Screenshots**    — "Take a screenshot"
🌤️  **Weather**        — "What's the weather in Karachi?"
⏰ **Reminders**      — "Remind me to call Ahmed in 30 minutes"
🔊 **Volume**         — "Turn up the volume" / "Mute audio"
📋 **Clipboard**      — "What's in my clipboard?"
💻 **Terminal**       — "Run ls -la in the terminal"

**Meta commands:**
  • "clear history" — wipe conversation memory
  • "memory status" — check memory usage
  • "help" — show this message
  • "exit" / "quit" — shut down {ASSISTANT_NAME}

Just talk naturally — I understand context and can chain actions!"""

    # ─── Error Handling ───────────────────────────────────────────────────────

    @staticmethod
    def _handle_api_error(error: Exception) -> str:
        """
        Translate Gemini API errors into user-friendly messages.
        
        Args:
            error: The exception from the Gemini API call.
        Returns:
            Human-readable error message.
        """
        err_str = str(error).lower()

        if "api_key" in err_str or "invalid" in err_str or "authentication" in err_str:
            return ("There's an issue with my API key. "
                    "Please check that GEMINI_API_KEY is set correctly in your .env file.")

        if "quota" in err_str or "rate" in err_str or "429" in err_str:
            return ("I've hit the API rate limit. "
                    "Please wait a moment before trying again. "
                    "If this keeps happening, check your Gemini API quota.")

        if "network" in err_str or "connection" in err_str or "timeout" in err_str:
            return ("I'm having trouble reaching the Gemini API. "
                    "Please check your internet connection and try again.")

        if "safety" in err_str or "blocked" in err_str:
            return ("That request was flagged by the safety filter. "
                    "Could you rephrase it differently?")

        if "503" in err_str or "overloaded" in err_str:
            return ("The Gemini API is temporarily overloaded. "
                    "Please try again in a few seconds.")

        return (f"I encountered an unexpected error: {error}\n"
                "Please try again, or restart me if the problem persists.")
