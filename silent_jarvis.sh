#!/bin/bash
# silent_jarvis.sh — Launch Jarvis with ALSA/JACK noise suppressed

export PYTHONWARNINGS="ignore"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d "venv" ]; then
    echo "Error: venv not found. Run setup.sh first."
    exit 1
fi

source venv/bin/activate

# Filter ALSA/JACK stderr noise while keeping real errors visible
python3 main.py 2> >(grep -v -E \
    "ALSA lib pcm|jack server|Cannot connect to server|JackShmReadWritePtr|\
pcm_oss|pcm_a52|confmisc|pcm_usb_stream|pcm_route|Unknown PCM|Invalid card|\
Failed to create secure directory|aplay:" >&2)
