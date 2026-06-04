"""
logger.py - Jarvis Real-Time Screen Logger
Shows a clean live log of everything Jarvis does.
"""

import logging
import os
from datetime import datetime

# Colors for terminal
class Colors:
    RESET   = "\033[0m"
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    GRAY    = "\033[90m"
    BOLD    = "\033[1m"

class ColorFormatter(logging.Formatter):
    """Colorized log formatter for terminal output."""

    LEVEL_COLORS = {
        "DEBUG":    Colors.GRAY,
        "INFO":     Colors.GREEN,
        "WARNING":  Colors.YELLOW,
        "ERROR":    Colors.RED,
        "CRITICAL": Colors.RED + Colors.BOLD,
    }

    PREFIX_COLORS = {
        "[Jarvis]":  Colors.CYAN,
        "[Tool]":    Colors.BLUE,
        "[Voice]":   Colors.YELLOW,
        "[Memory]":  Colors.GREEN,
        "[User]":    Colors.WHITE,
        "[Error]":   Colors.RED,
    }

    def format(self, record):
        time_str  = f"{Colors.GRAY}{self.formatTime(record, '%H:%M:%S')}{Colors.RESET}"
        level     = record.levelname.ljust(8)
        color     = self.LEVEL_COLORS.get(record.levelname, Colors.WHITE)
        level_str = f"{color}{level}{Colors.RESET}"
        msg       = record.getMessage()

        # Color known prefixes
        for prefix, pcolor in self.PREFIX_COLORS.items():
            if prefix in msg:
                msg = msg.replace(prefix, f"{pcolor}{prefix}{Colors.RESET}")

        return f"{time_str}  {level_str}  {msg}"


def setup_logger(name: str = "Jarvis", log_to_file: bool = True) -> logging.Logger:
    """
    Set up and return the Jarvis logger.
    Logs to both screen (colored) and file (plain text).
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()

    # ── Screen handler (colored) ──────────────────────────────────────────────
    screen = logging.StreamHandler()
    screen.setLevel(logging.INFO)
    screen.setFormatter(ColorFormatter(datefmt="%H:%M:%S"))
    logger.addHandler(screen)

    # ── File handler (plain text) ─────────────────────────────────────────────
    if log_to_file:
        os.makedirs("logs", exist_ok=True)
        filename = f"logs/jarvis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
        file_handler = logging.FileHandler(filename, encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s  [%(levelname)s]  %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(file_handler)
        print(f"{Colors.GRAY}[Logger] Saving logs to: {filename}{Colors.RESET}")

    return logger


def print_separator(char: str = "─", width: int = 60, color: str = Colors.GRAY):
    """Print a colored separator line."""
    print(f"{color}{char * width}{Colors.RESET}")


def print_jarvis_header():
    """Print a clean session start header."""
    print_separator("═", 60, Colors.CYAN)
    print(f"{Colors.CYAN}{Colors.BOLD}  JARVIS SESSION STARTED  —  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{Colors.RESET}")
    print_separator("═", 60, Colors.CYAN)
