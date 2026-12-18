"""Цветной вывод с уважением NO_COLOR, --color/--no-color и isatty."""

import os
import sys

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
BLUE = "\033[34m"
CYAN = "\033[36m"

_enabled = False


def setup(mode: str = "auto") -> None:
    """mode: 'auto' | 'always' | 'never'"""
    global _enabled
    if mode == "never":
        _enabled = False
    elif mode == "always":
        _enabled = True
    else:
        if os.environ.get("NO_COLOR"):
            _enabled = False
        elif not sys.stdout.isatty():
            _enabled = False
        else:
            _enabled = True


def enabled() -> bool:
    return _enabled


def c(text: str, code: str) -> str:
    if not _enabled:
        return text
    return f"{code}{text}{RESET}"

