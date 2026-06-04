"""
tools.py - Jarvis Automation Tools (Ubuntu Linux)
All laptop automation functions invoked by Jarvis commands.
"""

import os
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

# Map friendly names to Linux commands
APP_MAP = {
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
}


@register("open_app")
def open_app(app_name: str) -> str:
    """
    Open an application by name on Ubuntu Linux.
    
    Args:
        app_name: Name of the application to open (e.g. 'firefox', 'terminal').
    Returns:
        Status message string.
    """
    try:
        app_key = app_name.lower().strip()
        command = APP_MAP.get(app_key)

        if command:
            subprocess.Popen(command.split(), stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return f"Opening {app_name}."
        else:
            # Try launching it directly as a command
            if shutil.which(app_key):
                subprocess.Popen([app_key], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL)
                return f"Launching {app_name}."
            # Last resort: use xdg-open
            subprocess.Popen(["xdg-open", app_key], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
            return f"Attempting to open {app_name} with xdg-open."
    except FileNotFoundError:
        return f"Error: '{app_name}' is not installed or not found in PATH."
    except Exception as e:
        return f"Error opening {app_name}: {e}"


# ─── Type Text ────────────────────────────────────────────────────────────────

@register("type_text")
def type_text(text: str) -> str:
    """
    Type text into the currently focused window using xdotool.
    
    Args:
        text: The text to type.
    Returns:
        Status message string.
    """
    try:
        if not shutil.which("xdotool"):
            return "Error: xdotool is not installed. Run: sudo apt install xdotool"

        # Small delay to allow user to focus the target window
        time.sleep(0.5)
        subprocess.run(
            ["xdotool", "type", "--clearmodifiers", "--delay", "30", text],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
        )
        return f"Typed the text successfully."
    except subprocess.CalledProcessError as e:
        return f"Error typing text: {e.stderr.decode().strip()}"
    except Exception as e:
        return f"Error typing text: {e}"


# ─── Web Search ───────────────────────────────────────────────────────────────

@register("search_web")
def search_web(query: str) -> str:
    """
    Open a web search in the default browser.
    
    Args:
        query: The search query.
    Returns:
        Status message string.
    """
    try:
        encoded = urllib.parse.quote_plus(query)
        url = f"https://www.google.com/search?q={encoded}"
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
        return f"Searching the web for: {query}"
    except Exception as e:
        # Fallback to Python webbrowser module
        try:
            url = f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}"
            webbrowser.open(url)
            return f"Searching the web for: {query}"
        except Exception as e2:
            return f"Error opening browser: {e} / {e2}"


# ─── File Creation ────────────────────────────────────────────────────────────

@register("create_file")
def create_file(filename: str, content: str = "") -> str:
    """
    Create a file with the given content.
    
    Args:
        filename: Path or name of the file to create. Relative paths resolve to ~/Documents/.
        content: Text content to write into the file.
    Returns:
        Status message string.
    """
    try:
        # If no directory given, place in ~/Documents
        if not os.path.dirname(filename):
            docs_dir = os.path.expanduser("~/Documents")
            os.makedirs(docs_dir, exist_ok=True)
            filepath = os.path.join(docs_dir, filename)
        else:
            filepath = os.path.expanduser(filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)

        return f"File created: {filepath}"
    except PermissionError:
        return f"Error: Permission denied when creating {filename}."
    except Exception as e:
        return f"Error creating file '{filename}': {e}"


# ─── Screenshot ───────────────────────────────────────────────────────────────

@register("take_screenshot")
def take_screenshot() -> str:
    """
    Take a screenshot and save it to ~/Pictures/Jarvis/.
    Uses scrot if available, falls back to gnome-screenshot.
    
    Returns:
        Status message with file path.
    """
    try:
        os.makedirs(SCREENSHOT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = os.path.join(SCREENSHOT_DIR, f"screenshot_{timestamp}.png")

        if shutil.which("scrot"):
            time.sleep(0.3)  # Let any UI settle
            subprocess.run(["scrot", filepath], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        elif shutil.which("gnome-screenshot"):
            subprocess.run(["gnome-screenshot", "-f", filepath], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        elif shutil.which("import"):  # ImageMagick
            subprocess.run(["import", "-window", "root", filepath], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        else:
            return ("Error: No screenshot tool found. "
                    "Install one: sudo apt install scrot")

        return f"Screenshot saved to: {filepath}"
    except subprocess.CalledProcessError as e:
        return f"Error taking screenshot: {e.stderr.decode().strip()}"
    except Exception as e:
        return f"Error taking screenshot: {e}"


# ─── Weather ──────────────────────────────────────────────────────────────────

@register("get_weather")
def get_weather(city: str = "") -> str:
    """
    Get current weather for a city using the free wttr.in service.
    No API key required.
    
    Args:
        city: City name (empty = auto-detect by IP).
    Returns:
        Weather summary string.
    """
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
        return f"Error fetching weather (check internet connection): {e}"
    except Exception as e:
        return f"Error getting weather for '{city}': {e}"


# ─── Reminder ─────────────────────────────────────────────────────────────────

@register("set_reminder")
def set_reminder(message: str, minutes: int = 5) -> str:
    """
    Set a reminder that pops up after X minutes using a background thread.
    Uses notify-send for desktop notifications (falls back to terminal bell).
    
    Args:
        message: The reminder message.
        minutes: Minutes from now to trigger the reminder.
    Returns:
        Confirmation string.
    """
    try:
        minutes = int(minutes)
        if minutes <= 0:
            return "Error: Reminder time must be a positive number of minutes."

        def _remind():
            time.sleep(minutes * 60)
            notify_msg = f"⏰ Reminder: {message}"
            if shutil.which("notify-send"):
                subprocess.run(
                    ["notify-send", "-u", "critical", "-t", "0",
                     "Jarvis Reminder", message],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            # Also print to terminal so it's never missed
            print(f"\n\n{'='*50}")
            print(notify_msg)
            print(f"{'='*50}\n")

        thread = threading.Thread(target=_remind, daemon=True)
        thread.start()

        fire_time = datetime.now().strftime("%H:%M") if minutes < 60 else ""
        return (f"Reminder set! I'll remind you in {minutes} minute(s): "
                f"\"{message}\"")
    except ValueError:
        return "Error: Minutes must be a valid integer."
    except Exception as e:
        return f"Error setting reminder: {e}"


# ─── Volume Control ───────────────────────────────────────────────────────────

@register("control_volume")
def control_volume(action: str = "get", level: int = None) -> str:
    """
    Control system audio volume using amixer (ALSA).
    
    Args:
        action: 'up', 'down', 'mute', 'unmute', 'set', or 'get'.
        level: Volume percentage (0-100), used when action is 'set'.
    Returns:
        Status/current volume string.
    """
    try:
        if not shutil.which("amixer"):
            # Try pactl (PulseAudio)
            return _control_volume_pulse(action, level)

        if action == "up":
            subprocess.run(["amixer", "-q", "sset", "Master", "10%+"],
                           check=True, stdout=subprocess.DEVNULL)
            return "Volume increased by 10%."

        elif action == "down":
            subprocess.run(["amixer", "-q", "sset", "Master", "10%-"],
                           check=True, stdout=subprocess.DEVNULL)
            return "Volume decreased by 10%."

        elif action == "mute":
            subprocess.run(["amixer", "-q", "sset", "Master", "mute"],
                           check=True, stdout=subprocess.DEVNULL)
            return "Volume muted."

        elif action == "unmute":
            subprocess.run(["amixer", "-q", "sset", "Master", "unmute"],
                           check=True, stdout=subprocess.DEVNULL)
            return "Volume unmuted."

        elif action == "set":
            if level is None:
                return "Error: Please specify a volume level (0-100)."
            level = max(0, min(100, int(level)))
            subprocess.run(["amixer", "-q", "sset", "Master", f"{level}%"],
                           check=True, stdout=subprocess.DEVNULL)
            return f"Volume set to {level}%."

        elif action == "get":
            result = subprocess.run(
                ["amixer", "sget", "Master"],
                capture_output=True, text=True
            )
            # Parse current volume from output like [75%] [on]
            import re
            match = re.search(r'\[(\d+)%\].*\[(on|off)\]', result.stdout)
            if match:
                vol, state = match.group(1), match.group(2)
                mute_str = " (muted)" if state == "off" else ""
                return f"Current volume: {vol}%{mute_str}"
            return "Could not read current volume."

        else:
            return f"Unknown volume action: '{action}'. Use: up/down/mute/unmute/set/get"

    except subprocess.CalledProcessError as e:
        return f"Error controlling volume: {e}"
    except Exception as e:
        return f"Error controlling volume: {e}"


def _control_volume_pulse(action: str, level: int = None) -> str:
    """PulseAudio/PipeWire fallback using pactl."""
    try:
        if not shutil.which("pactl"):
            return "Error: Neither amixer nor pactl found. Cannot control volume."

        if action == "up":
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "+10%"],
                           check=True)
            return "Volume increased by 10%."
        elif action == "down":
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "-10%"],
                           check=True)
            return "Volume decreased by 10%."
        elif action == "mute":
            subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "1"],
                           check=True)
            return "Volume muted."
        elif action == "unmute":
            subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "0"],
                           check=True)
            return "Volume unmuted."
        elif action == "set" and level is not None:
            level = max(0, min(100, int(level)))
            subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@",
                             f"{level}%"], check=True)
            return f"Volume set to {level}%."
        else:
            return "PulseAudio volume control: use up/down/mute/unmute/set."
    except Exception as e:
        return f"Error with pactl: {e}"


# ─── Clipboard ────────────────────────────────────────────────────────────────

@register("read_clipboard")
def read_clipboard() -> str:
    """
    Read the current clipboard contents using xclip or xsel.
    
    Returns:
        Clipboard text or error message.
    """
    try:
        if shutil.which("xclip"):
            result = subprocess.run(
                ["xclip", "-selection", "clipboard", "-o"],
                capture_output=True, text=True, timeout=5,
            )
            content = result.stdout.strip()
        elif shutil.which("xsel"):
            result = subprocess.run(
                ["xsel", "--clipboard", "--output"],
                capture_output=True, text=True, timeout=5,
            )
            content = result.stdout.strip()
        else:
            return ("Error: No clipboard tool found. "
                    "Install one: sudo apt install xclip")

        if not content:
            return "The clipboard is empty."
        # Truncate very long clipboard content
        if len(content) > 500:
            return f"Clipboard (first 500 chars):\n{content[:500]}..."
        return f"Clipboard contents:\n{content}"

    except subprocess.TimeoutExpired:
        return "Error: Clipboard read timed out."
    except Exception as e:
        return f"Error reading clipboard: {e}"


# ─── Terminal Command ─────────────────────────────────────────────────────────

# Commands that are never allowed for safety
_BLOCKED_COMMANDS = {
    "rm -rf /", "rm -rf /*", "mkfs", "dd if=/dev/zero",
    "> /dev/sda", "chmod -R 777 /", ":(){ :|:& };:",
    "shutdown", "reboot", "halt", "poweroff",
}


@register("run_command")
def run_command(command: str) -> str:
    """
    Execute a terminal command and return its output.
    Dangerous system-level commands are blocked.
    
    Args:
        command: The shell command to execute.
    Returns:
        Command stdout/stderr output or error message.
    """
    try:
        # Safety check
        cmd_lower = command.strip().lower()
        for blocked in _BLOCKED_COMMANDS:
            if blocked in cmd_lower:
                return (f"Error: The command '{command}' is blocked for safety. "
                        "I won't run commands that could damage your system.")

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=os.path.expanduser("~"),
        )

        output_parts = []
        if result.stdout.strip():
            output_parts.append(result.stdout.strip())
        if result.stderr.strip():
            output_parts.append(f"[stderr]: {result.stderr.strip()}")

        if not output_parts:
            if result.returncode == 0:
                return f"Command executed successfully (no output)."
            else:
                return f"Command exited with code {result.returncode} (no output)."

        output = "\n".join(output_parts)
        # Cap output length
        if len(output) > 1500:
            output = output[:1500] + "\n... [output truncated]"

        return f"Command output:\n{output}"

    except subprocess.TimeoutExpired:
        return "Error: Command timed out after 30 seconds."
    except Exception as e:
        return f"Error running command '{command}': {e}"


# ─── Dispatcher ───────────────────────────────────────────────────────────────

def dispatch_tool(tool_name: str, args: dict[str, Any]) -> str:
    """
    Look up and call a registered tool by name with the given arguments.
    
    Args:
        tool_name: Name of the tool (must be in TOOL_REGISTRY).
        args: Dictionary of keyword arguments for the tool.
    Returns:
        String result from the tool.
    """
    if tool_name not in TOOL_REGISTRY:
        available = ", ".join(TOOL_REGISTRY.keys())
        return f"Error: Unknown tool '{tool_name}'. Available tools: {available}"

    try:
        func = TOOL_REGISTRY[tool_name]
        return func(**args)
    except TypeError as e:
        return f"Error: Wrong arguments for tool '{tool_name}': {e}"
    except Exception as e:
        return f"Error executing tool '{tool_name}': {e}"
