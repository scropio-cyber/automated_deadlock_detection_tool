"""
Theme manager for dark/light modes and semantic colors.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class Theme:
    name: str
    background: str
    foreground: str
    accent_safe: str
    accent_risk: str
    accent_deadlock: str


LIGHT_THEME = Theme(
    name="light",
    background="#ffffff",
    foreground="#111111",
    accent_safe="#2e7d32",
    accent_risk="#f9a825",
    accent_deadlock="#c62828",
)

DARK_THEME = Theme(
    name="dark",
    background="#121212",
    foreground="#f5f5f5",
    accent_safe="#66bb6a",
    accent_risk="#ffeb3b",
    accent_deadlock="#ef5350",
)


def get_theme(name: str) -> Theme:
    if name.lower() == "light":
        return LIGHT_THEME
    return DARK_THEME


