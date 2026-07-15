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
| UI | CustomTkinter |

## Hardware target

- Ryzen 7 7735HS, 24 GB RAM, no dedicated GPU
- Default model: `medium` (fallback `small` for speed)
- Batch post-processing only (not real-time)

## Folder structure

```
Sumarizer/
├── src/sumarizer/       # Application code
├── sessions/              # Recordings + transcripts + summaries
├── scripts/smoke_test.py
├── docs/                  # Project documentation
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

## Known limitations

- CPU transcription is slow (~1–2x realtime with medium model)
- Diarization accuracy drops with 6+ overlapping speakers
- Requires FFmpeg installed on PATH
- Python 3.14 is not supported (use 3.12 venv)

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
