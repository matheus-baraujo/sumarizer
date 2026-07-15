"""Discord-inspired visual tokens for the Sumarizer GUI."""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk

from sumarizer.models.session import SessionStatus

# Surfaces (Discord luminance layers — muted slate, not saturated navy)
BG_APP = "#1e1f22"
BG_SIDEBAR = "#2b2d31"
BG_MAIN = "#313338"
BG_INPUT = "#383a40"
BG_HOVER = "#3f4147"
BG_SELECTED = "#404249"

# Brand / accents (Blurple)
ACCENT = "#5865f2"
ACCENT_HOVER = "#4752c4"
ACCENT_MUTED = "#3c45a5"

# Text
TEXT_PRIMARY = "#f2f3f5"
TEXT_BODY = "#dbdee1"
TEXT_MUTED = "#949ba4"
TEXT_ON_ACCENT = "#ffffff"

# Semantic (Discord status)
DANGER = "#f23f43"
DANGER_HOVER = "#da373c"
SUCCESS = "#23a559"
WARNING = "#f0b232"

THEME_PATH = Path(__file__).resolve().parent / "themes" / "sumarizer.json"

PRIMARY_BTN: dict[str, str] = {
    "fg_color": ACCENT,
    "hover_color": ACCENT_HOVER,
    "text_color": TEXT_ON_ACCENT,
    "border_width": 0,
}

DANGER_BTN: dict[str, str] = {
    "fg_color": DANGER,
    "hover_color": DANGER_HOVER,
    "text_color": TEXT_PRIMARY,
    "border_width": 0,
}

SECONDARY_BTN: dict[str, object] = {
    "fg_color": BG_INPUT,
    "hover_color": BG_HOVER,
    "text_color": TEXT_PRIMARY,
    "border_width": 0,
}

SELECTED_SESSION_BTN: dict[str, object] = {
    "fg_color": BG_SELECTED,
    "hover_color": BG_SELECTED,
    "text_color": TEXT_PRIMARY,
    "border_width": 1,
    "border_color": ACCENT,
}

SESSION_BTN: dict[str, object] = {
    "fg_color": BG_SIDEBAR,
    "hover_color": BG_HOVER,
    "text_color": TEXT_PRIMARY,
    "border_width": 0,
}

OPTION_MENU: dict[str, object] = {
    "fg_color": BG_INPUT,
    "button_color": BG_HOVER,
    "button_hover_color": BG_SELECTED,
    "text_color": TEXT_BODY,
    "dropdown_fg_color": BG_SIDEBAR,
    "dropdown_hover_color": BG_HOVER,
    "dropdown_text_color": TEXT_BODY,
    "height": 32,
    "corner_radius": 8,
}


def apply_theme() -> None:
    """Load appearance mode and custom color theme before creating windows."""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme(str(THEME_PATH))


def status_color(status: SessionStatus | str) -> str:
    value = status.value if isinstance(status, SessionStatus) else str(status)
    mapping = {
        SessionStatus.RECORDING.value: DANGER,
        SessionStatus.RECORDED.value: WARNING,
        SessionStatus.PROCESSING.value: WARNING,
        SessionStatus.TRANSCRIBED.value: ACCENT,
        SessionStatus.COMPLETED.value: SUCCESS,
        SessionStatus.ERROR.value: DANGER,
    }
    return mapping.get(value, TEXT_MUTED)


def status_bar_color(text: str) -> str:
    lowered = text.lower()
    if lowered.startswith("recording"):
        return DANGER
    if lowered.startswith("processing"):
        return WARNING
    if "complete" in lowered or lowered.startswith("saved"):
        return SUCCESS
    if lowered.startswith("error") or "failed" in lowered:
        return DANGER
    if lowered.startswith("selected"):
        return ACCENT
    return TEXT_MUTED
