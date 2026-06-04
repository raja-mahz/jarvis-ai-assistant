"""
voice.py - Jarvis Voice Interface
Speech-to-text using speech_recognition + text-to-speech using pyttsx3.
Auto-falls back to text input if microphone is not available.
"""

import sys
import threading
from typing import Optional

from config import (
    TTS_RATE, TTS_VOLUME, TTS_VOICE_INDEX,
    MIC_TIMEOUT, MIC_PHRASE_LIMIT, ENERGY_THRESHOLD,
    ASSISTANT_NAME,
)


class VoiceInterface:
    """Handles speech recognition and text-to-speech for Jarvis."""

    def __init__(self):
        self.mic_available = False
        self.tts_available = False
        self.recognizer = None
        self.microphone = None
        self.tts_engine = None
        self._tts_lock = threading.Lock()

        self._init_tts()
        self._init_stt()

    # ─── Initialization ───────────────────────────────────────────────────────

    def _init_tts(self) -> None:
        """Initialize the pyttsx3 text-to-speech engine."""
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.setProperty("rate", TTS_RATE)
            engine.setProperty("volume", TTS_VOLUME)

            voices = engine.getProperty("voices")
            if voices and len(voices) > TTS_VOICE_INDEX:
                engine.setProperty("voice", voices[TTS_VOICE_INDEX].id)

            self.tts_engine = engine
            self.tts_available = True
            print(f"[Voice] Text-to-speech initialized ({len(voices)} voice(s) available).")
        except ImportError:
            print("[Voice] Warning: pyttsx3 not installed. TTS disabled.")
            print("        Install with: pip install pyttsx3")
        except Exception as e:
            print(f"[Voice] Warning: TTS init failed — {e}. Responses will be text-only.")

    def _init_stt(self) -> None:
        """Initialize speech recognition and test the microphone."""
        try:
            import speech_recognition as sr

            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold = ENERGY_THRESHOLD
            self.recognizer.dynamic_energy_threshold = True

            # Quick mic test
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)

            self.microphone = sr.Microphone
            self.mic_available = True
            print("[Voice] Microphone detected and ready.")

        except ImportError:
            print("[Voice] Warning: speech_recognition not installed. Voice input disabled.")
            print("        Install with: pip install SpeechRecognition")
        except OSError as e:
            print(f"[Voice] No microphone found ({e}). Falling back to text input.")
        except Exception as e:
            print(f"[Voice] Microphone init failed ({e}). Falling back to text input.")

    # ─── Speech-to-Text ───────────────────────────────────────────────────────

    def listen(self) -> Optional[str]:
        """
        Listen for a voice command and return transcribed text.
        Returns None if mic is unavailable or if listening fails.
        
        Returns:
            Transcribed text string, or None on failure.
        """
        if not self.mic_available or self.recognizer is None:
            return None

        try:
            import speech_recognition as sr

            print(f"[{ASSISTANT_NAME}] Listening... (speak now)")
            with self.microphone() as source:
                audio = self.recognizer.listen(
                    source,
                    timeout=MIC_TIMEOUT,
                    phrase_time_limit=MIC_PHRASE_LIMIT,
                )

            print("[Voice] Processing speech...")
            text = self.recognizer.recognize_google(audio)
            return text.strip()

        except Exception:
            # Import here to catch sr-specific exceptions
            try:
                import speech_recognition as sr
                pass
            except ImportError:
                return None

            # Re-check exception types dynamically
            try:
                from speech_recognition import (
                    WaitTimeoutError, UnknownValueError, RequestError
                )
                raise
            except ImportError:
                pass

            return None

    def listen_safe(self) -> Optional[str]:
        """
        Safe wrapper around listen() that catches all SR exceptions.
        
        Returns:
            Transcribed text or None.
        """
        if not self.mic_available:
            return None

        try:
            import speech_recognition as sr

            print(f"[{ASSISTANT_NAME}] Listening... (speak now)")
            with self.microphone() as source:
                try:
                    audio = self.recognizer.listen(
                        source,
                        timeout=MIC_TIMEOUT,
                        phrase_time_limit=MIC_PHRASE_LIMIT,
                    )
                except sr.WaitTimeoutError:
                    print("[Voice] No speech detected within timeout.")
                    return None

            try:
                text = self.recognizer.recognize_google(audio)
                if text:
                    print(f"[Voice] Heard: {text}")
                    return text.strip()
                return None
            except sr.UnknownValueError:
                print("[Voice] Could not understand audio. Please try again.")
                return None
            except sr.RequestError as e:
                print(f"[Voice] Google Speech API error: {e}")
                print("[Voice] Check your internet connection.")
                return None

        except Exception as e:
            print(f"[Voice] Unexpected error during listening: {e}")
            return None

    # ─── Text-to-Speech ───────────────────────────────────────────────────────

    def speak(self, text: str) -> None:
        """
        Speak the given text aloud using pyttsx3.
        Falls back silently if TTS is unavailable.
        
        Args:
            text: The text to speak.
        """
        if not self.tts_available or not self.tts_engine:
            return

        # Strip markdown-style formatting that sounds bad when spoken
        clean = self._clean_for_speech(text)
        if not clean.strip():
            return

        try:
            with self._tts_lock:
                self.tts_engine.say(clean)
                self.tts_engine.runAndWait()
        except RuntimeError as e:
            # pyttsx3 sometimes throws RuntimeError on runAndWait — reinit
            print(f"[Voice] TTS runtime error: {e}. Reinitializing...")
            self._init_tts()
        except Exception as e:
            print(f"[Voice] TTS error: {e}")

    def speak_async(self, text: str) -> None:
        """Speak text in a background thread (non-blocking)."""
        t = threading.Thread(target=self.speak, args=(text,), daemon=True)
        t.start()

    # ─── Utilities ────────────────────────────────────────────────────────────

    @staticmethod
    def _clean_for_speech(text: str) -> str:
        """
        Remove markdown symbols and tool JSON blocks so they aren't read aloud.
        
        Args:
            text: Raw response text.
        Returns:
            Cleaned text suitable for TTS.
        """
        import re

        # Remove ```tool ... ``` blocks entirely
        text = re.sub(r'```tool.*?```', '', text, flags=re.DOTALL)
        # Remove other code blocks
        text = re.sub(r'```.*?```', '', text, flags=re.DOTALL)
        # Remove inline code
        text = re.sub(r'`[^`]+`', '', text)
        # Remove markdown bold/italic
        text = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', text)
        # Remove markdown headers
        text = re.sub(r'^#+\s+', '', text, flags=re.MULTILINE)
        # Remove bullet/list markers
        text = re.sub(r'^\s*[-*•]\s+', '', text, flags=re.MULTILINE)
        # Remove URLs
        text = re.sub(r'https?://\S+', 'a web link', text)
        # Collapse whitespace
        text = re.sub(r'\n{2,}', '. ', text)
        text = re.sub(r'\s+', ' ', text).strip()

        # Cap length to avoid extremely long TTS reads
        if len(text) > 400:
            text = text[:400] + "... and more."

        return text

    def status(self) -> str:
        """Return a human-readable status of voice capabilities."""
        mic_status = "Microphone: ✓ Ready" if self.mic_available else "Microphone: ✗ Not found (text input mode)"
        tts_status = "Text-to-speech: ✓ Ready" if self.tts_available else "Text-to-speech: ✗ Not available"
        return f"{mic_status}\n{tts_status}"
