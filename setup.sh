#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# setup.sh — Jarvis AI Assistant Setup Script (Ubuntu Linux)
# Installs system dependencies, Python packages, and launches Jarvis.
# Usage: bash setup.sh
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

# ── Colors ────────────────────────────────────────────────────────────────────
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'  # No Color

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo -e "${CYAN}"
echo "╔══════════════════════════════════════════════════════╗"
echo "║          Jarvis AI Assistant — Setup Script          ║"
echo "║              Ubuntu Linux Edition                    ║"
echo "╚══════════════════════════════════════════════════════╝"
echo -e "${NC}"

# ── Step 1: Check OS ──────────────────────────────────────────────────────────
echo -e "${YELLOW}[1/7] Checking OS...${NC}"
if ! command -v apt-get &>/dev/null; then
    echo -e "${RED}Error: apt-get not found. This script requires Ubuntu/Debian Linux.${NC}"
    exit 1
fi
echo -e "${GREEN}  ✓ Ubuntu/Debian detected.${NC}"

# ── Step 2: Update apt & install system packages ───────────────────────────────
echo -e "${YELLOW}[2/7] Installing system packages (requires sudo)...${NC}"
sudo apt-get update -qq

PACKAGES=(
    python3
    python3-pip
    python3-venv
    python3-dev
    portaudio19-dev         # Required for pyaudio (microphone)
    espeak                  # TTS backend for pyttsx3
    espeak-ng               # Modern TTS engine
    ffmpeg                  # Audio processing
    xdotool                 # For typing text into windows
    scrot                   # Screenshot tool
    xclip                   # Clipboard access
    xsel                    # Clipboard access (fallback)
    libespeak-ng-dev        # espeak-ng development headers
    libasound2-dev          # ALSA audio headers
    alsa-utils              # amixer for volume control
    libnotify-bin           # notify-send for desktop notifications
    curl                    # Used for weather checks
    build-essential         # C compiler (needed by some Python packages)
)

for pkg in "${PACKAGES[@]}"; do
    if dpkg -l "$pkg" &>/dev/null; then
        echo -e "  ${GREEN}✓${NC} $pkg (already installed)"
    else
        echo -e "  Installing $pkg..."
        sudo apt-get install -y "$pkg" -qq 2>&1 | tail -1 || \
            echo -e "  ${YELLOW}⚠ Could not install $pkg (skipping)${NC}"
    fi
done

echo -e "${GREEN}  ✓ System packages installed.${NC}"

# ── Step 3: Python version check ──────────────────────────────────────────────
echo -e "${YELLOW}[3/7] Checking Python version...${NC}"
PYTHON_VERSION=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
PYTHON_MAJOR=$(echo "$PYTHON_VERSION" | cut -d. -f1)
PYTHON_MINOR=$(echo "$PYTHON_VERSION" | cut -d. -f2)

if [ "$PYTHON_MAJOR" -lt 3 ] || { [ "$PYTHON_MAJOR" -eq 3 ] && [ "$PYTHON_MINOR" -lt 9 ]; }; then
    echo -e "${RED}Error: Python 3.9 or newer is required. Found: $PYTHON_VERSION${NC}"
    echo "Install with: sudo apt install python3.11"
    exit 1
fi
echo -e "${GREEN}  ✓ Python $PYTHON_VERSION found.${NC}"

# ── Step 4: Create virtual environment ────────────────────────────────────────
echo -e "${YELLOW}[4/7] Setting up Python virtual environment...${NC}"
VENV_DIR="$SCRIPT_DIR/venv"

if [ -d "$VENV_DIR" ]; then
    echo -e "  ${YELLOW}⚠ Existing venv found. Removing and recreating...${NC}"
    rm -rf "$VENV_DIR"
fi

python3 -m venv "$VENV_DIR"
echo -e "${GREEN}  ✓ Virtual environment created at $VENV_DIR${NC}"

# Activate venv
source "$VENV_DIR/bin/activate"
echo -e "${GREEN}  ✓ Virtual environment activated.${NC}"

# ── Step 5: Install Python packages ───────────────────────────────────────────
echo -e "${YELLOW}[5/7] Installing Python packages...${NC}"

pip install --upgrade pip --quiet
pip install -r "$SCRIPT_DIR/requirements.txt" --quiet

# Verify critical imports
echo "  Verifying installations..."
python3 -c "import google.generativeai; print('  ✓ google-generativeai OK')"
python3 -c "import dotenv; print('  ✓ python-dotenv OK')"
python3 -c "import speech_recognition; print('  ✓ SpeechRecognition OK')" 2>/dev/null || \
    echo -e "  ${YELLOW}⚠ SpeechRecognition import failed (voice input may not work)${NC}"
python3 -c "import pyttsx3; print('  ✓ pyttsx3 OK')" 2>/dev/null || \
    echo -e "  ${YELLOW}⚠ pyttsx3 import failed (voice output may not work)${NC}"

echo -e "${GREEN}  ✓ Python packages installed.${NC}"

# ── Step 6: Configure .env ────────────────────────────────────────────────────
echo -e "${YELLOW}[6/7] Configuring environment...${NC}"
ENV_FILE="$SCRIPT_DIR/.env"

if [ ! -f "$ENV_FILE" ]; then
    cat > "$ENV_FILE" <<'EOF'
# Jarvis AI Assistant Configuration
# Get your free Gemini API key at: https://aistudio.google.com/app/apikey

GEMINI_API_KEY=your_api_key_here

# Optional: set your name for personalized responses
USER_NAME=Sir
EOF
    echo -e "${GREEN}  ✓ Created .env file at $ENV_FILE${NC}"
    echo -e "${RED}  ⚠ IMPORTANT: Edit .env and add your Gemini API key!${NC}"
    echo -e "    Get a free key at: ${CYAN}https://aistudio.google.com/app/apikey${NC}"
else
    echo -e "${GREEN}  ✓ .env file already exists.${NC}"
    # Check if key has been set
    if grep -q "your_api_key_here" "$ENV_FILE"; then
        echo -e "${RED}  ⚠ WARNING: You still need to add your Gemini API key to .env!${NC}"
        echo -e "    Get a free key at: ${CYAN}https://aistudio.google.com/app/apikey${NC}"
    fi
fi

# Create screenshots directory
mkdir -p "$HOME/Pictures/Jarvis"
echo -e "${GREEN}  ✓ Screenshot directory created: ~/Pictures/Jarvis${NC}"

# ── Step 7: Launch ────────────────────────────────────────────────────────────
echo -e "${YELLOW}[7/7] Setup complete!${NC}"
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║            Jarvis setup complete! 🚀                 ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════╝${NC}"
echo ""

# Check if API key is configured before launching
if grep -q "your_api_key_here" "$ENV_FILE" 2>/dev/null; then
    echo -e "${RED}⚠ Cannot launch: GEMINI_API_KEY is not set in .env${NC}"
    echo ""
    echo "Steps to finish setup:"
    echo "  1. Get a free key: https://aistudio.google.com/app/apikey"
    echo "  2. Edit .env:  nano $ENV_FILE"
    echo "  3. Replace 'your_api_key_here' with your actual key"
    echo "  4. Run Jarvis: source venv/bin/activate && python3 main.py"
    exit 0
fi

echo -e "Launching ${CYAN}Jarvis${NC}..."
echo "(Press Ctrl+C to stop)"
echo ""

cd "$SCRIPT_DIR"
python3 main.py
