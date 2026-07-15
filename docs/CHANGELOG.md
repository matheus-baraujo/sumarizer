# Changelog

All notable changes to Sumarizer are documented here.

## [Unreleased]

### Added
- Desktop GUI launchers without typing in a prompt (`scripts/launch_gui.bat`, `scripts/launch_gui.vbs`)
- Future PyInstaller `.exe` roadmap documented under PROJECT.md (frozen paths, onedir, external deps)
- Transcription language selector on Record tab (en/pt/es/fr/auto) persisted per session (`src/sumarizer/ui/record_tab.py`, `src/sumarizer/models/session.py`)
- WhisperX `auto` maps to `None` for language detection (`src/sumarizer/pipeline/transcribe.py`)
- ADR-002: per-session STT language vs env (`docs/ADR/002-session-transcription-language.md`)

### Changed
- Default `LANGUAGE` is `auto` when omitted from `.env` (`src/sumarizer/config.py`)

### Fixed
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
