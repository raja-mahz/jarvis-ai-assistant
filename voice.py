"""
voice.py - Jarvis Voice Interface
Speech-to-text via SpeechRecognition + TTS via pyttsx3 (espeak fallback).
"""

import os
import re
import shutil
import subprocess
import threading
import warnings
warnings.filterwarnings("ignore")

from typing import Optional

from config import (
    TTS_RATE, TTS_VOLUME, TTS_VOICE_INDEX,
    MIC_TIMEOUT, MIC_PHRASE_LIMIT, ENERGY_THRESHOLD,
    ASSISTANT_NAME,
)


class VoiceInterface:
    """Handles speech recognition and text-to-speech."""

    def __init__(self):
        self.mic_available:  bool = False
        self.tts_available:  bool = False
        self.tts_engine           = None
        self.recognizer           = None
        self.microphone           = None
        self._tts_lock            = threading.Lock()
        self._use_espeak_fallback: bool = False

        self._init_tts()
        self._init_stt()

    # ─── Init ─────────────────────────────────────────────────────────────────

    def _init_tts(self) -> None:
        """Initialise TTS: pyttsx3 with espeak driver, fallback to raw espeak."""
        try:
            import pyttsx3
            engine = pyttsx3.init(driverName="espeak")
            engine.setProperty("rate",   TTS_RATE)
            engine.setProperty("volume", TTS_VOLUME)
            voices = engine.getProperty("voices") or []
            if voices and len(voices) > TTS_VOICE_INDEX:
                engine.setProperty("voice", voices[TTS_VOICE_INDEX].id)
            self.tts_engine    = engine
            self.tts_available = True
            print(f"[Voice] TTS ready ({len(voices)} voice(s)).")
        except ImportError:
            print("[Voice] pyttsx3 not installed — TTS disabled.")
        except Exception as e:
            # Fallback: call espeak/espeak-ng directly
            if shutil.which("espeak-ng") or shutil.which("espeak"):
                self._use_espeak_fallback = True
                self.tts_available        = True
                print(f"[Voice] pyttsx3 failed ({e}). Using espeak directly.")
            else:
                print(f"[Voice] TTS unavailable: {e}")

    def _init_stt(self) -> None:
        """Initialise microphone and speech recogniser."""
        try:
            import speech_recognition as sr
            self.recognizer = sr.Recognizer()
            self.recognizer.energy_threshold        = ENERGY_THRESHOLD
            self.recognizer.dynamic_energy_threshold = True

            with sr.Microphone() as src:
                self.recognizer.adjust_for_ambient_noise(src, duration=0.5)

            self.microphone    = sr.Microphone
            self.mic_available = True
            print("[Voice] Microphone ready.")
        except ImportError:
            print("[Voice] SpeechRecognition not installed — voice input disabled.")
        except OSError as e:
            print(f"[Voice] No microphone ({e}) — text-only mode.")
        except Exception as e:
            print(f"[Voice] Mic init failed ({e}) — text-only mode.")

    # ─── Speech-to-Text ───────────────────────────────────────────────────────

    def listen_safe(self) -> Optional[str]:
        """Listen for a voice command; returns text or None."""
        if not self.mic_available or self.recognizer is None:
            return None
        try:
            import speech_recognition as sr
            print(f"[{ASSISTANT_NAME}] Listening...")
            with self.microphone() as src:
                try:
                    audio = self.recognizer.listen(
                        src,
                        timeout=MIC_TIMEOUT,
                        phrase_time_limit=MIC_PHRASE_LIMIT,
                    )
                except sr.WaitTimeoutError:
                    return None
            try:
                text = self.recognizer.recognize_google(audio)
                if text:
                    print(f"[Voice] Heard: {text}")
                    return text.strip()
                return None
            except sr.UnknownValueError:
                print("[Voice] Could not understand audio.")
                return None
            except sr.RequestError as e:
                print(f"[Voice] Google Speech API error: {e}")
                return None
        except Exception as e:
            print(f"[Voice] Unexpected listen error: {e}")
            return None

    # ─── Text-to-Speech ───────────────────────────────────────────────────────

    def speak(self, text: str) -> None:
        """Speak text aloud (blocking)."""
        if not self.tts_available:
            return
        clean = self._clean_for_speech(text)
        if not clean:
            return

        if self._use_espeak_fallback:
            self._espeak_direct(clean)
            return

        if not self.tts_engine:
            return

        try:
            with self._tts_lock:
                self.tts_engine.say(clean)
                self.tts_engine.runAndWait()
        except RuntimeError as e:
            print(f"[Voice] TTS error ({e}) — reinitialising.")
            self._init_tts()
        except Exception as e:
            print(f"[Voice] TTS error: {e}")

    def speak_async(self, text: str) -> None:
        """Speak text in a background thread (non-blocking)."""
        threading.Thread(target=self.speak, args=(text,), daemon=True).start()

    def _espeak_direct(self, text: str) -> None:
        """Call espeak-ng (or espeak) as a subprocess."""
        try:
            cmd = "espeak-ng" if shutil.which("espeak-ng") else "espeak"
            subprocess.Popen(
                [cmd, "-s", str(TTS_RATE), "-a", "200", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception as e:
            print(f"[Voice] espeak error: {e}")

    # ─── Utilities ────────────────────────────────────────────────────────────

    @staticmethod
    def _clean_for_speech(text: str) -> str:
        """Strip markdown and tool blocks so they aren't spoken aloud."""
        text = re.sub(r'```tool.*?```',   '', text, flags=re.DOTALL)
        text = re.sub(r'```.*?```',       '', text, flags=re.DOTALL)
        text = re.sub(r'\[Tool result:.*?\]', '', text, flags=re.DOTALL)
        text = re.sub(r'`[^`]+`',         '', text)
        text = re.sub(r'\*{1,3}([^*]+)\*{1,3}', r'\1', text)
        text = re.sub(r'^#+\s+',          '', text, flags=re.MULTILINE)
        text = re.sub(r'^\s*[-*•]\s+',   '', text, flags=re.MULTILINE)
        text = re.sub(r'https?://\S+',   'a link', text)
        text = re.sub(r'\n{2,}',         '. ',  text)
        text = re.sub(r'\s+',            ' ',   text).strip()
        if len(text) > 400:
            text = text[:400] + "..."
        return text

    def status(self) -> str:
        mic = "✓ Ready" if self.mic_available else "✗ Not found (text mode)"
        tts = "✓ Ready" if self.tts_available else "✗ Unavailable"
        return f"Microphone: {mic}\nText-to-speech: {tts}"
