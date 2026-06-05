"""
tools.py - Jarvis Automation Tools (Ubuntu Linux)
All laptop automation functions invoked by the AI.
"""

import os
import re
import subprocess
import shutil
import webbrowser
import time
import threading
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

from config import SCREENSHOT_DIR, WEATHER_API_URL


# ─── Registry ─────────────────────────────────────────────────────────────────

TOOL_REGISTRY: dict[str, callable] = {}


def register(name: str):
    """Decorator to register a function as a named tool."""
    def decorator(func):
        TOOL_REGISTRY[name] = func
        return func
    return decorator


# ─── App Launcher ─────────────────────────────────────────────────────────────

APP_MAP: dict[str, str] = {
    "browser":        "xdg-open https://www.google.com",
    "chrome":         "google-chrome",
    "firefox":        "firefox",
    "terminal":       "x-terminal-emulator",
    "files":          "xdg-open ~",
    "file manager":   "xdg-open ~",
    "nautilus":       "nautilus",
    "text editor":    "gedit",
    "gedit":          "gedit",
    "notepad":        "gedit",
    "calculator":     "gnome-calculator",
    "calendar":       "gnome-calendar",
    "settings":       "gnome-control-center",
    "music":          "rhythmbox",
    "videos":         "totem",
    "images":         "eog",
    "office":         "libreoffice",
    "writer":         "libreoffice --writer",
    "spreadsheet":    "libreoffice --calc",
    "presentation":   "libreoffice --impress",
    "vscode":         "code",
    "vs code":        "code",
    "code":           "code",
    "discord":        "discord",
    "slack":          "slack",
    "zoom":           "zoom",
    "vlc":            "vlc",
    "gimp":           "gimp",
    "thunar":         "thunar",
    "nemo":           "nemo",
    "kate":           "kate",
    "mousepad":       "mousepad",
    "telegram":       "telegram-desktop",
    "spotify":        "spotify",
    "obs":            "obs",
}


@register("open_app")
def open_app(app_name: str) -> str:
    """Open an application by name on Ubuntu Linux."""
    try:
        app_key = app_name.lower().strip()
        command = APP_MAP.get(app_key)

        if command:
            subprocess.Popen(
                command.split(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return f"Opening {app_name}."

        # Try launching directly as a command
        if shutil.which(app_key):
            subprocess.Popen(
                [app_key],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return f"Launching {app_name}."

        # Last resort: xdg-open
        subprocess.Popen(
            ["xdg-open", app_key],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return f"Attempting to open {app_name}."

    except FileNotFoundError:
        return f"Error: '{app_name}' is not installed or not found in PATH."
    except Exception as e:
        return f"Error opening {app_name}: {e}"


@register("kill_app")
def kill_app(app_name: str) -> str:
    """Close/kill a running application by name."""
    try:
        result = subprocess.run(
            ["pkill", "-f", app_name],
            capture_output=True, text=True
        )
        if result.returncode == 0:
            return f"Closed {app_name}."
        else:
            return f"No running process found matching '{app_name}'."
    except Exception as e:
        return f"Error closing {app_name}: {e}"


# ─── Type Text ────────────────────────────────────────────────────────────────

@register("type_text")
def type_text(text: str) -> str:
    """Type text into the currently focused window using xdotool."""
    try:
        if not shutil.which("xdotool"):
            return "Error: xdotool not installed. Run: sudo apt install xdotool"
        time.sleep(0.5)
        subprocess.run(
            ["xdotool", "type", "--clearmodifiers", "--delay", "30", text],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        return "Typed the text successfully."
    except subprocess.CalledProcessError as e:
        return f"Error typing text: {e.stderr.decode().strip()}"
    except Exception as e:
        return f"Error typing text: {e}"


# ─── Web Search ───────────────────────────────────────────────────────────────

@register("search_web")
def search_web(query: str) -> str:
    """Open a Google search in the default browser."""
    try:
        url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
        subprocess.Popen(
            ["xdg-open", url],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return f"Searching the web for: {query}"
    except Exception:
        try:
            webbrowser.open(
                f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
            )
            return f"Searching the web for: {query}"
        except Exception as e:
            return f"Error opening browser: {e}"


# ─── File Operations ──────────────────────────────────────────────────────────

@register("create_file")
def create_file(filename: str, content: str = "") -> str:
    """Create a file with the given content. Defaults to ~/Documents/."""
    try:
        if not os.path.dirname(filename):
            docs_dir = os.path.expanduser("~/Documents")
            os.makedirs(docs_dir, exist_ok=True)
            filepath = os.path.join(docs_dir, filename)
        else:
            filepath = os.path.expanduser(filename)
            parent = os.path.dirname(filepath)
            if parent:
                os.makedirs(parent, exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return f"File created: {filepath}"

    except PermissionError:
        return f"Error: Permission denied when creating {filename}."
    except Exception as e:
        return f"Error creating file '{filename}': {e}"


@register("read_file")
def read_file(filepath: str) -> str:
    """Read and return the contents of a text file."""
    try:
        path = os.path.expanduser(filepath)
        if not os.path.exists(path):
            return f"Error: File not found: {path}"
        size = os.path.getsize(path)
        if size > 50_000:
            return f"Error: File is too large to read ({size // 1024} KB). Max 50 KB."
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
        lines = content.count("\n") + 1
        return f"File: {path} ({lines} lines)\n\n{content[:3000]}" + (
            "\n... [truncated]" if len(content) > 3000 else ""
        )
    except Exception as e:
        return f"Error reading file '{filepath}': {e}"


@register("list_files")
def list_files(directory: str = "~", pattern: str = "") -> str:
    """List files in a directory, optionally filtered by pattern."""
    try:
        path = os.path.expanduser(directory)
        if not os.path.isdir(path):
            return f"Error: '{directory}' is not a directory."

        entries = sorted(os.listdir(path))
        if pattern:
            import fnmatch
            entries = [e for e in entries if fnmatch.fnmatch(e.lower(), f"*{pattern.lower()}*")]

        if not entries:
            return f"No files found in {path}" + (f" matching '{pattern}'." if pattern else ".")

        lines = []
        for name in entries[:50]:  # cap at 50
            full = os.path.join(path, name)
            if os.path.isdir(full):
                lines.append(f"  📁 {name}/")
            else:
                size = os.path.getsize(full)
                size_str = f"{size // 1024} KB" if size >= 1024 else f"{size} B"
                lines.append(f"  📄 {name}  ({size_str})")

        result = f"Contents of {path}:\n" + "\n".join(lines)
        if len(entries) > 50:
            result += f"\n  ... and {len(entries) - 50} more"
        return result

    except PermissionError:
        return f"Error: Permission denied reading '{directory}'."
    except Exception as e:
        return f"Error listing files: {e}"


# ─── Screenshot ───────────────────────────────────────────────────────────────

@register("take_screenshot")
def take_screenshot() -> str:
    """Take a screenshot and save it to ~/Pictures/Jarvis/."""
    try:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(SCREENSHOT_DIR, f"screenshot_{timestamp}.png")

        if shutil.which("scrot"):
            time.sleep(0.3)
            subprocess.run(["scrot", filepath], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        elif shutil.which("gnome-screenshot"):
            subprocess.run(["gnome-screenshot", "-f", filepath], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        elif shutil.which("import"):
            subprocess.run(["import", "-window", "root", filepath], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        else:
            return "Error: No screenshot tool found. Install: sudo apt install scrot"

        return f"Screenshot saved: {filepath}"

    except subprocess.CalledProcessError as e:
        return f"Error taking screenshot: {e.stderr.decode().strip()}"
    except Exception as e:
        return f"Error taking screenshot: {e}"


# ─── Weather ──────────────────────────────────────────────────────────────────

@register("get_weather")
def get_weather(city: str = "") -> str:
    """Get current weather using wttr.in (no API key needed)."""
    try:
        city_encoded = urllib.parse.quote(city) if city else ""
        url = f"{WEATHER_API_URL}/{city_encoded}?format=3"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.68.0"})
        with urllib.request.urlopen(req, timeout=10) as response:
            weather = response.read().decode("utf-8").strip()
        if not weather:
            return f"Could not retrieve weather for {city or 'your location'}."
        return f"Weather: {weather}"
    except urllib.error.URLError as e:
        return f"Error fetching weather (check internet): {e}"
    except Exception as e:
        return f"Error getting weather: {e}"


# ─── Reminder ─────────────────────────────────────────────────────────────────

# Track active reminders so we can list them
_active_reminders: list[dict] = []
_reminders_lock = threading.Lock()


@register("set_reminder")
def set_reminder(message: str, minutes: int = 5) -> str:
    """Set a desktop reminder for X minutes from now."""
    try:
        minutes = int(minutes)
        if minutes <= 0:
            return "Error: Reminder time must be a positive number of minutes."

        fire_at = datetime.now().timestamp() + minutes * 60

        def _remind():
            time.sleep(minutes * 60)
            if shutil.which("notify-send"):
                subprocess.run(
                    ["notify-send", "-u", "critical", "-t", "0",
                     "Jarvis Reminder", message],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            print(f"\n\n{'─'*50}")
            print(f"⏰  REMINDER: {message}")
            print(f"{'─'*50}\n")
            # Remove from active list
            with _reminders_lock:
                _active_reminders[:] = [
                    r for r in _active_reminders if r["fire_at"] != fire_at
                ]

        with _reminders_lock:
            _active_reminders.append({"message": message, "fire_at": fire_at, "minutes": minutes})

        threading.Thread(target=_remind, daemon=True).start()
        return f"Reminder set for {minutes} minute(s): \"{message}\""

    except ValueError:
        return "Error: Minutes must be a valid number."
    except Exception as e:
        return f"Error setting reminder: {e}"


@register("list_reminders")
def list_reminders() -> str:
    """List all active reminders."""
    with _reminders_lock:
        if not _active_reminders:
            return "No active reminders."
        now = datetime.now().timestamp()
        lines = []
        for r in _active_reminders:
            remaining = max(0, int((r["fire_at"] - now) / 60))
            lines.append(f"  • \"{r['message']}\" — in ~{remaining} minute(s)")
        return "Active reminders:\n" + "\n".join(lines)


# ─── Volume Control ───────────────────────────────────────────────────────────

@register("control_volume")
def control_volume(action: str = "get", level: int = None) -> str:
    """Control system audio volume. Actions: up/down/mute/unmute/set/get."""
    # Prefer pactl (PulseAudio/PipeWire) — more reliable on modern Ubuntu
    if shutil.which("pactl"):
        return _volume_pactl(action, level)
    if shutil.which("amixer"):
        return _volume_amixer(action, level)
    return "Error: No volume control tool found (install alsa-utils or pulseaudio-utils)."


def _volume_pactl(action: str, level: int = None) -> str:
    try:
        if action == "up":
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Volume increased by 10%."
        elif action == "down":
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Volume decreased by 10%."
        elif action == "mute":
            subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Audio muted."
        elif action == "unmute":
            subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return "Audio unmuted."
        elif action == "set":
            if level is None:
                return "Error: Specify a level (0-100)."
            level = max(0, min(100, int(level)))
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{level}%"],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return f"Volume set to {level}%."
        elif action == "get":
            result = subprocess.run(
                ["pactl", "get-sink-volume", "@DEFAULT_SINK@"],
                capture_output=True, text=True
            )
            match = re.search(r'(\d+)%', result.stdout)
            vol = match.group(1) if match else "unknown"
            mute_result = subprocess.run(
                ["pactl", "get-sink-mute", "@DEFAULT_SINK@"],
                capture_output=True, text=True
            )
            muted = "yes" in mute_result.stdout.lower()
            return f"Volume: {vol}%" + (" (muted)" if muted else "")
        else:
            return f"Unknown action '{action}'. Use: up/down/mute/unmute/set/get"
    except Exception as e:
        return f"Volume error: {e}"


def _volume_amixer(action: str, level: int = None) -> str:
    try:
        if action == "up":
            subprocess.run(["amixer", "-q", "sset", "Master", "10%+"], check=True,
                           stdout=subprocess.DEVNULL)
            return "Volume increased by 10%."
        elif action == "down":
            subprocess.run(["amixer", "-q", "sset", "Master", "10%-"], check=True,
                           stdout=subprocess.DEVNULL)
            return "Volume decreased by 10%."
        elif action == "mute":
            subprocess.run(["amixer", "-q", "sset", "Master", "mute"], check=True,
                           stdout=subprocess.DEVNULL)
            return "Audio muted."
        elif action == "unmute":
            subprocess.run(["amixer", "-q", "sset", "Master", "unmute"], check=True,
                           stdout=subprocess.DEVNULL)
            return "Audio unmuted."
        elif action == "set":
            if level is None:
                return "Error: Specify a level (0-100)."
            level = max(0, min(100, int(level)))
            subprocess.run(["amixer", "-q", "sset", "Master", f"{level}%"], check=True,
                           stdout=subprocess.DEVNULL)
            return f"Volume set to {level}%."
        elif action == "get":
            result = subprocess.run(["amixer", "sget", "Master"], capture_output=True, text=True)
            match = re.search(r'\[(\d+)%\].*\[(on|off)\]', result.stdout)
            if match:
                vol, state = match.group(1), match.group(2)
                return f"Volume: {vol}%" + (" (muted)" if state == "off" else "")
            return "Could not read volume."
        else:
            return f"Unknown action '{action}'."
    except Exception as e:
        return f"Volume error: {e}"


# ─── Clipboard ────────────────────────────────────────────────────────────────

@register("read_clipboard")
def read_clipboard() -> str:
    """Read the current clipboard contents."""
    try:
        tool = None
        if shutil.which("xclip"):
            result = subprocess.run(
                ["xclip", "-selection", "clipboard", "-o"],
                capture_output=True, text=True, timeout=5,
            )
            content = result.stdout
        elif shutil.which("xsel"):
            result = subprocess.run(
                ["xsel", "--clipboard", "--output"],
                capture_output=True, text=True, timeout=5,
            )
            content = result.stdout
        else:
            return "Error: Install xclip: sudo apt install xclip"

        content = content.strip()
        if not content:
            return "The clipboard is empty."
        if len(content) > 500:
            return f"Clipboard (first 500 chars):\n{content[:500]}..."
        return f"Clipboard contents:\n{content}"

    except subprocess.TimeoutExpired:
        return "Error: Clipboard read timed out."
    except Exception as e:
        return f"Error reading clipboard: {e}"


@register("write_clipboard")
def write_clipboard(text: str) -> str:
    """Write text to the clipboard."""
    try:
        if shutil.which("xclip"):
            proc = subprocess.run(
                ["xclip", "-selection", "clipboard"],
                input=text, text=True, capture_output=True, timeout=5,
            )
        elif shutil.which("xsel"):
            proc = subprocess.run(
                ["xsel", "--clipboard", "--input"],
                input=text, text=True, capture_output=True, timeout=5,
            )
        else:
            return "Error: Install xclip: sudo apt install xclip"
        return f"Copied to clipboard: \"{text[:60]}{'...' if len(text) > 60 else ''}\""
    except Exception as e:
        return f"Error writing clipboard: {e}"


# ─── System Info ──────────────────────────────────────────────────────────────

@register("get_system_info")
def get_system_info() -> str:
    """Get current system stats: CPU, RAM, disk, uptime, battery."""
    lines = []
    try:
        # Uptime
        with open("/proc/uptime") as f:
            secs = float(f.read().split()[0])
        h, m = int(secs // 3600), int((secs % 3600) // 60)
        lines.append(f"Uptime: {h}h {m}m")

        # CPU usage (1-second sample)
        result = subprocess.run(
            ["top", "-bn1"],
            capture_output=True, text=True, timeout=5
        )
        cpu_match = re.search(r'%Cpu.*?(\d+\.?\d*)\s*id', result.stdout)
        if cpu_match:
            idle = float(cpu_match.group(1))
            lines.append(f"CPU usage: {100 - idle:.1f}%")

        # RAM
        with open("/proc/meminfo") as f:
            mem = {}
            for line in f:
                k, v = line.split(":")
                mem[k.strip()] = int(v.strip().split()[0])
        total_mb = mem["MemTotal"] // 1024
        avail_mb = mem["MemAvailable"] // 1024
        used_mb = total_mb - avail_mb
        lines.append(f"RAM: {used_mb} MB used / {total_mb} MB total")

        # Disk
        result = subprocess.run(
            ["df", "-h", "/"],
            capture_output=True, text=True
        )
        disk_line = result.stdout.strip().split("\n")[-1].split()
        if len(disk_line) >= 5:
            lines.append(f"Disk (/): {disk_line[2]} used / {disk_line[1]} total ({disk_line[4]} full)")

        # Battery (if available)
        bat_path = "/sys/class/power_supply/BAT0/capacity"
        bat_status = "/sys/class/power_supply/BAT0/status"
        if os.path.exists(bat_path):
            cap = open(bat_path).read().strip()
            status = open(bat_status).read().strip() if os.path.exists(bat_status) else ""
            lines.append(f"Battery: {cap}% ({status})")

    except Exception as e:
        lines.append(f"(Some info unavailable: {e})")

    return "\n".join(lines) if lines else "Could not retrieve system info."


# ─── Terminal Command ─────────────────────────────────────────────────────────

# Hard-blocked destructive patterns
_BLOCKED_PATTERNS = [
    r"rm\s+-rf\s+/",
    r"mkfs",
    r"dd\s+if=/dev/zero",
    r">\s*/dev/sd",
    r"chmod\s+-R\s+777\s+/",
    r":\(\)\s*\{",        # fork bomb
    r"\bshutdown\b",
    r"\breboot\b",
    r"\bhalt\b",
    r"\bpoweroff\b",
    r"mv\s+.*\s+/dev/null",
]
_BLOCKED_RE = re.compile("|".join(_BLOCKED_PATTERNS), re.IGNORECASE)


@register("run_command")
def run_command(command: str) -> str:
    """Execute a terminal command and return output. Dangerous commands are blocked."""
    try:
        if _BLOCKED_RE.search(command):
            return (f"Blocked: '{command}' matches a dangerous pattern. "
                    "I won't run commands that could damage your system.")

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=os.path.expanduser("~"),
        )

        parts = []
        if result.stdout.strip():
            parts.append(result.stdout.strip())
        if result.stderr.strip():
            parts.append(f"[stderr]: {result.stderr.strip()}")

        if not parts:
            return (
                "Command ran successfully (no output)."
                if result.returncode == 0
                else f"Command exited with code {result.returncode}."
            )

        output = "\n".join(parts)
        if len(output) > 2000:
            output = output[:2000] + "\n... [truncated]"
        return output

    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 30 seconds."
    except Exception as e:
        return f"Error running command: {e}"


# ─── Dispatcher ───────────────────────────────────────────────────────────────

def dispatch_tool(tool_name: str, args: dict[str, Any]) -> str:
    """Look up and call a registered tool by name."""
    if tool_name not in TOOL_REGISTRY:
        available = ", ".join(sorted(TOOL_REGISTRY.keys()))
        return f"Unknown tool '{tool_name}'. Available: {available}"
    try:
        return TOOL_REGISTRY[tool_name](**args)
    except TypeError as e:
        return f"Wrong arguments for '{tool_name}': {e}"
    except Exception as e:
        return f"Error in '{tool_name}': {e}"
