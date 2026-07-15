# Sumarizer — Project Documentation

Living reference for the Sumarizer RPG session recorder and summarizer.

## Overview

Local desktop app that:
1. Records system audio + microphone (WASAPI loopback)
2. Transcribes with speaker diarization (WhisperX + pyannote community-1)
3. Summarizes via local Ollama (Llama 3.1 8B)

All processing runs on-device. No paid APIs.

## Stack

| Layer | Technology |
|-------|------------|
| Runtime | Python 3.12 (venv) |
| Audio capture | PyAudioWPatch (WASAPI loopback) + soundfile |
| Transcription | WhisperX / faster-whisper (CPU, int8) |
| Diarization | pyannote speaker-diarization-community-1 |
| Summarization | Ollama @ 127.0.0.1:11434 |
| UI | CustomTkinter (dark theme Discord-inspired: slate + Blurple) |

## Hardware target

- Ryzen 7 7735HS, 24 GB RAM, no dedicated GPU
- Default model: `medium` (fallback `small` for speed)
- Batch post-processing only (not real-time)

## Folder structure

```
Sumarizer/
├── src/sumarizer/         # Application code
│   └── ui/
│       ├── theme.py       # Color tokens + button variants
│       ├── themes/
│       │   └── sumarizer.json  # CustomTkinter color theme
│       └── widgets/
│           └── option_menu.py  # StyledOptionMenu (CTk popup selects)
├── sessions/              # Recordings + transcripts + summaries
├── scripts/
│   ├── launch_gui.bat     # GUI launcher (console on errors)
│   ├── launch_gui.vbs     # GUI launcher (no console; use for shortcuts)
│   └── smoke_test.py
├── docs/                  # Project documentation
├── sumarizer.spec         # PyInstaller stub (not production-ready)
└── .cache/                # ML model caches (HF, torch)
```

## Data flow

```
Record (loopback + mic, profile, language) → WAV 16kHz + session.json
  → WhisperX transcribe + align + diarize (language from session; auto → detect)
  → transcript.json / .txt / .srt
  → Ollama summarize (chunked if long)
  → summary.md
```

Language for STT is chosen on the Record tab and saved on `SessionMetadata.language`
(`en` | `pt` | `es` | `fr` | `auto`). `auto` becomes `None` for WhisperX (native detection).

## Configuration

Copy `.env.example` to `.env.local` and set:

- `HF_TOKEN` — Hugging Face read token (pyannote license accepted)
- `OLLAMA_BASE_URL` — must stay local (`127.0.0.1` or `localhost`)
- `WHISPER_MODEL`, `DEVICE`, `COMPUTE_TYPE`
- `LANGUAGE` — optional fallback (`auto` default; CLI / old sessions). Prefer the GUI selector.

## CLI commands

```bash
sumarizer check
sumarizer devices
sumarizer record --title "RPG Session"
sumarizer pipeline <session_id>
sumarizer list
sumarizer rename-speaker <session_id> SPEAKER_00 DM
```

## GUI

```bash
python -m sumarizer.main --gui
# or simply:
python -m sumarizer.main
```

Layout: sidebar (session history) + tabs Record / Results + status bar. Visual system is dark-first with Discord slate layers (`#1e1f22` / `#2b2d31` / `#313338`) and Blurple accent (`#5865f2`); see ADR-003. Theme loads from `ui/themes/sumarizer.json` via `apply_theme()` before the window is created; semantic colors (status, Stop/danger, selection) live in `ui/theme.py`. Record-tab selects use `StyledOptionMenu` (custom CTk popup; see ADR-004) instead of native `tk.Menu`.

### Desktop launcher

After venv + `pip install -e .`:

- `scripts/launch_gui.vbs` — prefer for Desktop / Start Menu shortcuts (no console flash)
- `scripts/launch_gui.bat` — same run; keeps a console open if launch fails

Both scripts set the working directory to the project root so `PROJECT_ROOT` in `src/sumarizer/config.py` finds `.env.local` and `sessions/`. The `.bat` prefers `.venv\Scripts\python.exe`, then `py -3.12`, then `python`.

## Future executable build

Daily use should stay on the venv + desktop launcher. A Windows `.exe` is only worthwhile for distributing to another machine that already has the same external stack.

### External deps the `.exe` will not replace

- **FFmpeg** on PATH
- **Ollama** local (`127.0.0.1`) + model (e.g. `llama3.1:8b`)
- **HF_TOKEN** + pyannote license (`.env.local` or env)
- Disk for model caches (WhisperX / pyannote weights are not practical to embed)

The artifact packages **Python code + libraries**, not a fully offline ML appliance.

### Work required before a reliable build

| Issue | Location | Future fix |
|-------|----------|------------|
| `PROJECT_ROOT` from `__file__` breaks when frozen | `src/sumarizer/config.py` | Detect `sys.frozen`; use `Path(sys.executable).parent` as data root (onedir) |
| Current `onefile` + torch/whisperx | `sumarizer.spec` | Prefer **onedir** (`COLLECT`); onefile is slow/fragile for ML |
| Incomplete hidden imports / datas | `sumarizer.spec` | Collect customtkinter assets; add pyannote, faster_whisper, ctranslate2, torch hooks |
| `console=False` hides crashes | EXE | Debug builds with `console=True` or file logging |
| Huge binary size | build | Expect multi-GB; exclude CUDA when CPU-only |
| Theme JSON not bundled | `sumarizer.spec` | Add `datas` for `ui/themes/sumarizer.json` (see ADR-003) |

Write an ADR when implementing (onedir vs onefile, data next to exe, external deps). Optional: `scripts/build_exe.bat`. Smoke-test GUI, env discovery, and a short pipeline on the artifact.

Tentative today (not validated as production-ready):

```bash
pip install pyinstaller
pyinstaller sumarizer.spec
```

## Known limitations

- CPU transcription is slow (~1–2x realtime with medium model)
- Diarization accuracy drops with 6+ overlapping speakers
- Requires FFmpeg installed on PATH
- Python 3.14 is not supported (use 3.12 venv)
- PyInstaller packaging is experimental; desktop launcher is the supported launch path

## Performance baseline

Measured on Ryzen 7 7735HS (CPU-only, 24 GB RAM):

| Step | Time |
|------|------|
| Ollama generate (short prompt) | ~4s |
| WhisperX pipeline (2s synthetic WAV) | ~21s |

Run `python scripts/smoke_test.py` to re-measure on your machine.

## Cost safeguards

- Ollama URL validated to local hosts only
- No cloud API SDKs in dependencies
- pyannote community-1 self-hosted only
