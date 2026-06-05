"""
main.py - Jarvis AI Assistant Entry Point
"""

import os
import sys
import signal
import time
import readline   # enables up-arrow history in text input (stdlib, no install)

from logger import setup_logger, print_jarvis_header

jarvis_log = setup_logger()

# ─── Banner ───────────────────────────────────────────────────────────────────

BANNER = r"""
     ____.                  .__
    |    |____ _______ _  __|__| ______
    |    \__  \\_  __ \ \/ /  |/  ___/
/\__|    |/ __ \|  | \/\  /|  |\___ \
\________(____  /__|   \/  |__/____  >
              \/                   \/
        AI Laptop Assistant — Ubuntu Linux
        Powered by Google Gemini 2.5 Flash
"""

_C_CYAN  = "\033[96m"
_C_GREEN = "\033[92m"
_C_RESET = "\033[0m"

# ─── Shutdown ─────────────────────────────────────────────────────────────────

_shutdown = False

def _handle_signal(sig, frame):
    global _shutdown
    _shutdown = True
    print(f"\n[Jarvis] Signal received — shutting down...")

signal.signal(signal.SIGINT,  _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


# ─── Entry Point ─────────────────────────────────────────────────────────────

def main() -> None:
    global _shutdown

    print(_C_CYAN + BANNER + _C_RESET)
    print_jarvis_header()

    # ── Validate config ───────────────────────────────────────────────────────
    from config import validate_config, ASSISTANT_NAME, USER_NAME
    ok, msg = validate_config()
    if not ok:
        print(f"\033[91m[Error] {msg}\033[0m")
        sys.exit(1)

    # ── Memory ────────────────────────────────────────────────────────────────
    try:
        from memory import Memory
        memory = Memory()
        print(f"[Jarvis] Memory ready ({memory.summary()}).")
    except Exception as e:
        print(f"[Jarvis] Warning: Memory unavailable ({e}). Running without persistence.")
        memory = _NullMemory()

    # ── AI engine ─────────────────────────────────────────────────────────────
    try:
        from jarvis import Jarvis
        ai = Jarvis(memory=memory)
    except RuntimeError as e:
        print(f"\033[91m[Error] {e}\033[0m")
        sys.exit(1)
    except Exception as e:
        print(f"\033[91m[Error] Startup failed: {e}\033[0m")
        sys.exit(1)

    # ── Voice ─────────────────────────────────────────────────────────────────
    try:
        from voice import VoiceInterface
        voice = VoiceInterface()
        print(voice.status())
    except Exception as e:
        print(f"[Jarvis] Voice unavailable ({e}). Text-only mode.")
        voice = _NullVoice()

    # ── Welcome ───────────────────────────────────────────────────────────────
    input_hint = "I can hear you — just speak!" if voice.mic_available else "Type your commands below."
    welcome = f"Hello {USER_NAME}! I'm {ASSISTANT_NAME}, your AI assistant. {input_hint}"
    _print_response(welcome, ASSISTANT_NAME)
    voice.speak_async(f"Hello {USER_NAME}! I'm {ASSISTANT_NAME}, ready to help.")

    # ── Main loop ─────────────────────────────────────────────────────────────
    input_mode = "text"
    error_streak = 0

    while not _shutdown:
        try:
            user_input = _get_input(voice, input_mode, USER_NAME)

            if user_input is None:
                error_streak += 1
                if error_streak >= 5:
                    print("[Jarvis] Too many voice errors — switching to text input.")
                    input_mode = "text"
                    error_streak = 0
                continue

            error_streak = 0
            user_input = user_input.strip()

            if not user_input:
                continue

            # ── Exit ──────────────────────────────────────────────────────────
            if user_input.lower() in ("exit", "quit", "bye", "goodbye", "shutdown", "stop"):
                farewell = f"Goodbye, {USER_NAME}! Have a great day."
                _print_response(farewell, ASSISTANT_NAME)
                voice.speak_async(farewell)
                time.sleep(0.5)
                break

            # ── Mode switching ────────────────────────────────────────────────
            if user_input.lower() in ("text mode", "switch to text", "disable voice"):
                input_mode = "text"
                _print_response("Switched to text input.", ASSISTANT_NAME)
                continue
            if user_input.lower() in ("voice mode", "switch to voice", "enable voice"):
                if voice.mic_available:
                    input_mode = "voice"
                    _print_response("Switched to voice input.", ASSISTANT_NAME)
                else:
                    _print_response("No microphone available.", ASSISTANT_NAME)
                continue

            # Echo in voice mode
            if input_mode == "voice":
                print(f"\033[93m[You]\033[0m {user_input}")

            # ── Process ───────────────────────────────────────────────────────
            response, was_streamed = ai.process(user_input)

            if not was_streamed:
                _print_response(response, ASSISTANT_NAME)
            else:
                print()  # spacing after streamed output

            voice.speak_async(response)

        except KeyboardInterrupt:
            _shutdown = True
            print("\n[Jarvis] Interrupted.")
            break
        except EOFError:
            print("\n[Jarvis] Input stream ended.")
            break
        except Exception as e:
            print(f"\033[91m[Jarvis] Loop error: {e}\033[0m")
            error_streak += 1
            if error_streak >= 5:
                print("[Jarvis] Too many errors — please restart.")
                break
            time.sleep(0.5)

    # ── Cleanup ───────────────────────────────────────────────────────────────
    try:
        memory.save()
        print("[Jarvis] Memory saved. Goodbye!")
    except Exception:
        pass


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _print_response(text: str, name: str) -> None:
    print(f"\n{_C_GREEN}[{name}]{_C_RESET} {text}\n")


def _get_input(voice, mode: str, user_name: str):
    """Get input from voice or text, return string or None."""
    if mode == "voice":
        return voice.listen_safe()
    try:
        return input(f"\033[93m[{user_name}]\033[0m ")
    except (EOFError, KeyboardInterrupt):
        raise


# ─── Null fallbacks ───────────────────────────────────────────────────────────

class _NullVoice:
    mic_available = False
    tts_available = False
    def listen_safe(self): return None
    def speak(self, text): pass
    def speak_async(self, text): pass
    def status(self): return "Voice: unavailable"


class _NullMemory:
    history = []
    session_start = ""
    filepath = ""
    def save(self): pass
    def add_user_message(self, t): self.history.append({"role": "user", "content": t})
    def add_assistant_message(self, t): pass
    def get_gemini_history(self): return []
    def clear(self): self.history.clear()
    def summary(self): return "memory unavailable"


# ─── Run ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    main()
