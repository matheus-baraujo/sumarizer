# Sumarizer

Local desktop app to record RPG sessions and meetings, transcribe with speaker diarization, and generate summaries — all on your machine, zero API cost.

## Features

- Record system audio (Discord/Zoom) + microphone via WASAPI loopback
- Transcribe with WhisperX and identify speakers (pyannote community-1)
- Summarize sessions with local Ollama (Llama 3.1 8B)
- Desktop GUI (CustomTkinter) and CLI
- Export sessions, rename speakers, session history

## Requirements

- Windows 10/11
- Python **3.12** (3.10–3.13 supported; **not** 3.14)
- FFmpeg on PATH
- [Ollama](https://ollama.com/download/windows) with `llama3.1:8b`
- Hugging Face token + [pyannote community-1 license](https://huggingface.co/pyannote/speaker-diarization-community-1) accepted
- ~20 GB free disk for models

## Quick start

```bash
cd Sumarizer

# Create venv (Python 3.12)
py -3.12 -m venv .venv
.venv\Scripts\activate

# Install
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -e .

# Configure
copy .env.example .env.local
# Edit .env.local — set HF_TOKEN

# Pull Ollama model
ollama pull llama3.1:8b

# Verify environment
sumarizer check
python scripts/smoke_test.py
```

## Usage

### GUI (default)

```bash
python -m sumarizer.main
```

### CLI

```bash
sumarizer devices                          # list audio devices
sumarizer record --title "RPG Session"     # record until Enter
sumarizer list                             # list sessions
sumarizer pipeline <session_id>            # transcribe + summarize
sumarizer rename-speaker <id> SPEAKER_00 DM
```

## Project docs

- [docs/PROJECT.md](docs/PROJECT.md) — architecture and configuration
- [docs/CHANGELOG.md](docs/CHANGELOG.md) — change history
- [docs/ADR/](docs/ADR/) — architecture decisions

## Build executable (optional)

```bash
pip install pyinstaller
pyinstaller sumarizer.spec
```

Output: `dist/Sumarizer.exe`

## License

Personal project. Dependencies have their own licenses (Whisper MIT, pyannote CC-BY-4.0, etc.).
