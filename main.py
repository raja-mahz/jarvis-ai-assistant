"""
main.py - Jarvis AI Assistant Entry Point
Runs the main loop: listens for voice or text input, gets AI response,
executes tools, speaks the reply.
"""

import os
import sys
import signal
from logger import setup_logger, print_jarvis_header, print_separator
jarvis_log = setup_logger()
import time


# ─── Startup Banner ───────────────────────────────────────────────────────────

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


def print_banner():
    print("\033[96m" + BANNER + "\033[0m")  # Cyan color


# ─── Graceful Shutdown ────────────────────────────────────────────────────────

_shutdown_requested = False


def _signal_handler(sig, frame):
    global _shutdown_requested
    print("\n\n[Jarvis] Shutdown signal received. Goodbye!")
    _shutdown_requested = True


signal.signal(signal.SIGINT, _signal_handler)
signal.signal(signal.SIGTERM, _signal_handler)


# ─── Main Loop ────────────────────────────────────────────────────────────────

def main():
    global _shutdown_requested

    print_banner()

    # ── Validate config ──────────────────────────────────────────────────────
    from config import validate_config, ASSISTANT_NAME, USER_NAME
    valid, msg = validate_config()
    if not valid:
        print(f"\033[91m[Error] {msg}\033[0m")
        sys.exit(1)

    print(f"[Jarvis] Starting up for {USER_NAME}...")

    # ── Initialize components ─────────────────────────────────────────────────
    try:
        from memory import Memory
        memory = Memory()
        print("[Jarvis] Memory loaded.")
    except Exception as e:
        print(f"[Jarvis] Warning: Memory init failed — {e}. Continuing without persistence.")
        from memory import Memory
        memory = Memory.__new__(Memory)
        memory.history = []
        memory.session_start = ""
        memory.filepath = ""
        memory.save = lambda: None
        memory.add_user_message = lambda t: memory.history.append({"role": "user", "content": t})
        memory.add_assistant_message = lambda t: None
        memory.get_gemini_history = lambda: []
        memory.clear = lambda: None
        memory.summary = lambda: "Memory unavailable."

    try:
        from jarvis import Jarvis
        ai = Jarvis(memory=memory)
    except RuntimeError as e:
        print(f"\033[91m[Error] {e}\033[0m")
        sys.exit(1)
    except Exception as e:
        print(f"\033[91m[Error] Unexpected startup error: {e}\033[0m")
        sys.exit(1)

    try:
        from voice import VoiceInterface
        voice = VoiceInterface()
        print(voice.status())
    except Exception as e:
        print(f"[Jarvis] Warning: Voice init failed — {e}. Text-only mode.")
        voice = _DummyVoice()

    # ── Welcome message ───────────────────────────────────────────────────────
    welcome = (
        f"Hello {USER_NAME}! I'm {ASSISTANT_NAME}, your AI laptop assistant. "
        f"{'I can hear you — just speak!' if voice.mic_available else 'Type your commands below.'} "
        f"Type 'help' to see what I can do."
    )
    print(f"\n\033[92m[{ASSISTANT_NAME}]\033[0m {welcome}\n")
    voice.speak(f"Hello {USER_NAME}! I'm {ASSISTANT_NAME}, ready to help.")

    # ── Main input loop ───────────────────────────────────────────────────────
    input_mode =  "text"
    consecutive_errors = 0
    max_consecutive_errors = 5

    while not _shutdown_requested:
        try:
            user_input = _get_input(voice, input_mode)

            if user_input is None:
                # Voice timeout or failure — stay in loop
                consecutive_errors += 1
                if consecutive_errors >= max_consecutive_errors:
                    print("[Jarvis] Too many consecutive voice errors. Switching to text input.")
                    input_mode = "text"
                    consecutive_errors = 0
                continue

            consecutive_errors = 0
            user_input = user_input.strip()

            if not user_input:
                continue

            # Exit commands
            if user_input.lower() in ("exit", "quit", "bye", "goodbye",
                                       "shut down", "shutdown", "stop"):
                farewell = f"Goodbye, {USER_NAME}! Have a great day."
                print(f"\n\033[92m[{ASSISTANT_NAME}]\033[0m {farewell}")
                voice.speak(farewell)
                break

            # Toggle input mode
            if user_input.lower() in ("switch to text", "text mode", "disable voice"):
                input_mode = "text"
                msg = "Switched to text input mode."
                print(f"\n\033[92m[{ASSISTANT_NAME}]\033[0m {msg}")
                voice.speak(msg)
                continue

            if user_input.lower() in ("switch to voice", "voice mode", "enable voice"):
                if voice.mic_available:
                    input_mode = "voice"
                    msg = "Switched to voice input mode."
                    print(f"\n\033[92m[{ASSISTANT_NAME}]\033[0m {msg}")
                    voice.speak(msg)
                else:
                    msg = "Microphone not available. Staying in text mode."
                    print(f"\n\033[92m[{ASSISTANT_NAME}]\033[0m {msg}")
                continue

            # Echo user input (for voice mode clarity)
            if input_mode == "voice":
                print(f"\033[93m[You]\033[0m {user_input}")

            # ── Get AI response ──────────────────────────────────────────────
            print(f"\033[90m[{ASSISTANT_NAME}] Thinking...\033[0m")
            response = ai.process(user_input)

            # Print response
            print(f"\n\033[92m[{ASSISTANT_NAME}]\033[0m {response}\n")

            # Speak response
            voice.speak(response)

        except KeyboardInterrupt:
            _shutdown_requested = True
            print("\n[Jarvis] Interrupted. Shutting down...")
            break
        except EOFError:
            # stdin closed (e.g. piped input finished)
            print("\n[Jarvis] Input stream ended. Shutting down.")
            break
        except Exception as e:
            print(f"\033[91m[Jarvis] Unexpected loop error: {e}\033[0m")
            consecutive_errors += 1
            if consecutive_errors >= max_consecutive_errors:
                print("[Jarvis] Too many errors. Please restart.")
                break
            time.sleep(0.5)

    # ── Cleanup ───────────────────────────────────────────────────────────────
    try:
        memory.save()
        print("[Jarvis] Memory saved.")
    except Exception:
        pass

    print(f"[Jarvis] Session ended. Goodbye, {USER_NAME}!")


# ─── Input Helper ─────────────────────────────────────────────────────────────

def _get_input(voice, mode: str):
    """
    Get user input via voice or text depending on current mode.
    
    Args:
        voice: VoiceInterface instance.
        mode: 'voice' or 'text'.
    Returns:
        Input string or None.
    """
    if mode == "voice":
        text = voice.listen_safe()
        if text is None:
            # Offer text fallback prompt
            try:
                print("\033[90m(No voice detected. Press Enter to type, or wait for mic)\033[0m", end="", flush=True)
                # Non-blocking: just return None to retry voice next iteration
            except Exception:
                pass
        return text
    else:
        try:
            from config import USER_NAME
            user_input = input(f"\033[93m[{USER_NAME}]\033[0m ")
            return user_input
        except (EOFError, KeyboardInterrupt):
            raise


# ─── Dummy Voice (fallback if VoiceInterface fails to import) ─────────────────

class _DummyVoice:
    """No-op voice interface used when voice.py fails to initialize."""
    mic_available = False
    tts_available = False

    def listen_safe(self):
        return None

    def speak(self, text: str) -> None:
        pass

    def status(self) -> str:
        return "Voice: unavailable (import error)"


# ─── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    main()
