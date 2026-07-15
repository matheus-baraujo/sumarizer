# Changelog

All notable changes to Sumarizer are documented here.

## [Unreleased]

### Added
- Custom StyledOptionMenu popup for Record selects (replaces native tk.Menu) (`src/sumarizer/ui/widgets/option_menu.py`)
- ADR-004: custom option dropdown vs CTk OptionMenu (`docs/ADR/004-custom-option-dropdown.md`)
- Discord-inspired CustomTkinter theme (slate + Blurple) (`src/sumarizer/ui/themes/sumarizer.json`, `src/sumarizer/ui/theme.py`)
- Session list rows with semantic status colors and selected-state highlight (`src/sumarizer/ui/app.py`)
- ADR-003: Discord-inspired GUI theme (`docs/ADR/003-ui-theme-discord-inspired.md`)
- Desktop GUI launchers without typing in a prompt (`scripts/launch_gui.bat`, `scripts/launch_gui.vbs`)
- Future PyInstaller `.exe` roadmap documented under PROJECT.md (frozen paths, onedir, external deps)
- Transcription language selector on Record tab (en/pt/es/fr/auto) persisted per session (`src/sumarizer/ui/record_tab.py`, `src/sumarizer/models/session.py`)
- WhisperX `auto` maps to `None` for language detection (`src/sumarizer/pipeline/transcribe.py`)
- ADR-002: per-session STT language vs env (`docs/ADR/002-session-transcription-language.md`)

### Changed
- StyledOptionMenu keeps trigger/dropdown width fixed with ellipsis for long labels (`src/sumarizer/ui/widgets/option_menu.py`)
- Record tab form uses a 2-column grid; OptionMenus styled as inputs (`src/sumarizer/ui/record_tab.py`, `src/sumarizer/ui/theme.py`)
- Window title is now "Sumarizer - session recorder" (`src/sumarizer/ui/app.py`)
- GUI palette swapped from navy/teal to Discord slate + Blurple for long-session comfort (`src/sumarizer/ui/theme.py`, `src/sumarizer/ui/themes/sumarizer.json`)
- GUI layout polish: primary/danger/secondary CTAs, muted section labels, status bar colors (`src/sumarizer/ui/`)
- Default `LANGUAGE` is `auto` when omitted from `.env` (`src/sumarizer/config.py`)

### Fixed
- StyledOptionMenu trigger width no longer shifts with label text; dropdown matches select width (`src/sumarizer/ui/widgets/option_menu.py`, `src/sumarizer/ui/record_tab.py`)
- Results/Record tab panels now fill the tab area (`pack fill/expand`) so transcript and summary are visible
- Selecting a session auto-opens the Transcript sub-tab in Results
- `session.json` now saves flat `SessionMetadata` instead of wrapped `Session` object (`src/sumarizer/models/session.py`)
- Legacy `session.json` format with `{metadata: {...}}` wrapper is supported on load
- `list_sessions()` uses `Session.load_metadata()` for consistent parsing (`src/sumarizer/storage.py`)
- `audio_path` normalized to forward slashes on save (`src/sumarizer/audio/capture.py`)
- UI shows error dialog instead of crashing when session load fails (`src/sumarizer/ui/app.py`)

### Added
- Initial project scaffold with CLI and CustomTkinter GUI
- WASAPI loopback + microphone recording (`src/sumarizer/audio/`)
- WhisperX transcription pipeline with diarization (`src/sumarizer/pipeline/transcribe.py`)
- Ollama summarization with RPG and meeting prompts (`src/sumarizer/pipeline/summarize.py`)
- Session storage, export, and speaker rename (`src/sumarizer/storage.py`)
- Smoke test script (`scripts/smoke_test.py`)
- Documentation governance rule and skill (`.cursor/rules/`, `.cursor/skills/`)
- ADR-001 local-only stack decision (`docs/ADR/001-local-only-stack.md`)
- PyInstaller spec for Windows build (`sumarizer.spec`)
