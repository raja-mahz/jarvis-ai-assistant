# Jarvis AI Assistant 🤖

A fully-featured AI laptop assistant for Ubuntu Linux, powered by **Google Gemini 2.5 Flash**.
Automates tasks through voice and text commands — open apps, search the web, manage files,
control volume, take screenshots, set reminders, and much more.

---

## Features

| Capability | Command Examples |
|---|---|
| 🖥️ Open Applications | "Open Firefox", "Launch the terminal", "Open VS Code" |
| ⌨️ Type Text | "Type 'Hello World' in the editor" |
| 🔍 Web Search | "Search for Python tutorials", "Look up the weather in Lahore" |
| 📄 Create Files | "Create a file called notes.txt with my shopping list" |
| 📸 Screenshots | "Take a screenshot", "Capture my screen" |
| 🌤️ Weather | "What's the weather in Karachi?" |
| ⏰ Reminders | "Remind me to take a break in 25 minutes" |
| 🔊 Volume Control | "Turn up the volume", "Mute audio", "Set volume to 60%" |
| 📋 Clipboard | "What's in my clipboard?", "Read my clipboard" |
| 💻 Terminal Commands | "Run ls in my home folder", "Show disk usage" |
| 🧠 Conversation Memory | Remembers context across sessions |
| 🎙️ Voice + Text Input | Speaks and listens (falls back to text if no mic) |

---

## Requirements

- **OS**: Ubuntu 20.04 / 22.04 / 24.04 (or any Debian-based Linux)
- **Python**: 3.9 or newer
- **Internet**: Required (Gemini API + weather)
- **Gemini API Key**: Free from [Google AI Studio](https://aistudio.google.com/app/apikey)
- **Hardware**: Works on low-spec machines (1GB RAM minimum)

---

## Quick Setup (One Command)

```bash
git clone <your-repo-url> jarvis
cd jarvis
bash setup.sh
```

The setup script will:
1. Install all system packages via apt
2. Create a Python virtual environment
3. Install all Python dependencies
4. Create your `.env` config file
5. Launch Jarvis

---

## Manual Setup

If you prefer step-by-step manual installation:

### Step 1 — Install System Dependencies

```bash
sudo apt update
sudo apt install -y \
    python3 python3-pip python3-venv python3-dev \
    portaudio19-dev espeak espeak-ng ffmpeg \
    xdotool scrot xclip xsel \
    libespeak-ng-dev libasound2-dev alsa-utils \
    libnotify-bin build-essential
```

### Step 2 — Create Virtual Environment

```bash
cd jarvis/
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install Python Packages

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4 — Get Your Free Gemini API Key

1. Visit [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click **"Create API key"**
4. Copy the key

### Step 5 — Configure Your `.env` File

```bash
cp .env.example .env   # or create it manually
nano .env
```

Edit the `.env` file:

```env
GEMINI_API_KEY=your_actual_key_here
USER_NAME=YourName
```

### Step 6 — Run Jarvis

```bash
source venv/bin/activate
python3 main.py
```

---

## Project Structure

```
jarvis/
├── main.py           ← Entry point & main loop
├── jarvis.py         ← Gemini AI engine & tool router
├── tools.py          ← All automation functions
├── voice.py          ← Speech recognition & TTS
├── memory.py         ← Conversation persistence
├── config.py         ← Settings & API config
├── requirements.txt  ← Python dependencies
├── setup.sh          ← Auto-setup & launch script
├── .env              ← Your API key (create this!)
└── memory.json       ← Auto-created: conversation history
```

---

## Usage

### Text Mode
Type commands at the `[YourName]` prompt:

```
[YourName] Open Firefox
[Jarvis] Opening Firefox.

[YourName] What's the weather in Islamabad?
[Jarvis] Weather: Islamabad: ⛅️ +32°C

[YourName] Create a file called todo.txt with "Buy groceries, Call mom, Water plants"
[Jarvis] File created: /home/user/Documents/todo.txt
```

### Voice Mode
If a microphone is detected, Jarvis listens automatically.
Speak naturally after the "Listening..." prompt.

### Switching Modes
```
[You] switch to text      ← force text input
[You] switch to voice     ← force voice input (if mic available)
```

### Special Commands

| Command | Effect |
|---|---|
| `help` | Show all capabilities |
| `clear history` | Wipe conversation memory |
| `memory status` | Show how much is remembered |
| `exit` / `quit` / `bye` | Shut down Jarvis |

---

## Troubleshooting

### "GEMINI_API_KEY is not set"
→ Open `.env` and add your key: `GEMINI_API_KEY=your_key_here`

### "No microphone found"
→ Jarvis automatically falls back to text input. No action needed.
→ To fix: check `arecord -l` to list audio devices.

### pyttsx3 / TTS errors on Ubuntu
```bash
sudo apt install espeak espeak-ng libespeak-ng-dev
pip install pyttsx3 --force-reinstall
```

### pyaudio fails to install
```bash
sudo apt install portaudio19-dev libasound2-dev
pip install pyaudio
```

### xdotool / type_text not working
```bash
sudo apt install xdotool
```
Note: `type_text` requires an X11 display session (not SSH without X forwarding).

### Screenshots fail
```bash
sudo apt install scrot
```

### Volume control errors
Jarvis tries `amixer` (ALSA) first, then `pactl` (PulseAudio/PipeWire).
```bash
sudo apt install alsa-utils       # for amixer
# or
sudo apt install pulseaudio-utils # for pactl
```

### API Rate Limit
The free Gemini tier has generous limits (60 requests/minute).
If you hit limits, wait 60 seconds and retry.

---

## Configuration Options (`config.py`)

| Setting | Default | Description |
|---|---|---|
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model to use |
| `TTS_RATE` | `175` | Speech speed (words/min) |
| `TTS_VOLUME` | `1.0` | Speech volume (0.0–1.0) |
| `MIC_TIMEOUT` | `5` | Seconds to wait for speech |
| `MAX_HISTORY_TURNS` | `20` | Conversation turns to remember |
| `SCREENSHOT_DIR` | `~/Pictures/Jarvis` | Where screenshots are saved |

---

## Privacy Notes

- Conversation history is stored locally in `memory.json`
- Voice input is processed via Google Speech API (requires internet)
- Weather uses the free [wttr.in](https://wttr.in) service (no account needed)
- No data is collected by this project

---

## License

MIT — free to use, modify, and distribute.

---

*Built with ❤️ for Ubuntu Linux. Powered by Google Gemini.*
