# ADR-003: Discord-inspired GUI theme (CustomTkinter)

## Status

Accepted (palette revised)

## Context

The Sumarizer GUI used CustomTkinter’s stock `dark` + `blue` theme (`#1F6AA5` accents, gray panels). That looked generic and weak for long RPG recording / transcript sessions. The product goal was a modern dark UI closer to Discord (layered surfaces, one saturated accent) without a full layout redesign or leaving CustomTkinter.

An early palette trial used navy `#001f3f` + teal `#00d1b2`. Saturated blue backgrounds next to a bright teal accent felt harsh and “neon” for multi-hour sessions, and diverged from Discord’s own luminance system.

## Decision

Ship a **theme + layout polish** (not a structural Discord clone):

1. **Custom theme JSON** at `src/sumarizer/ui/themes/sumarizer.json`, loaded with `ctk.set_default_color_theme(path)` before window creation.
2. **Python tokens** in `src/sumarizer/ui/theme.py` for semantic styles (primary / secondary / danger buttons, session status colors, status bar).
3. Keep current IA: session sidebar + Record/Results tabs. Improve selection highlight, CTA hierarchy (Record primary → Stop danger), and muted section labels.
4. **Palette**: Discord product tokens — slate surfaces `#1e1f22` / `#2b2d31` / `#313338` / `#383a40`, Blurple accent `#5865f2` (hover `#4752c4`), soft text `#dbdee1` / `#f2f3f5` / muted `#949ba4`, semantic green/yellow/red for status.

Package data includes `ui/themes/*.json` so installs retain the theme file.

## Consequences

- Dark mode only; no light theme in scope.
- Primary CTAs use white text on Blurple (matches Discord contrast practice).
- Future `.exe` builds must collect the theme JSON (PyInstaller `datas`) alongside CustomTkinter assets.
- A full Discord-like multi-rail layout would require larger CustomTkinter refactors and is deferred.
