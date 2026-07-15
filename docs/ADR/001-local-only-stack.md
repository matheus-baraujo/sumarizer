# ADR-001: Local-only stack (zero recurring cost)

## Status

Accepted

## Context

Sumarizer is a personal project for recording RPG sessions and generating transcripts with speaker labels and summaries. The user requires no recurring software costs and full local execution on a Windows notebook without dedicated GPU.

## Decision

Use a fully local pipeline:

- **Audio**: WASAPI loopback via PyAudioWPatch (no VB-Cable required)
- **ASR + diarization**: WhisperX with pyannote community-1 self-hosted
- **Summarization**: Ollama with Llama 3.1 8B on localhost only
- **Isolation**: Python 3.12 venv (not Docker — audio capture incompatible with Windows containers)

Explicitly avoid: OpenAI/Anthropic APIs, Hugging Face Inference API, pyannoteAI precision-2 cloud, Ollama cloud.

## Consequences

- Setup requires HF token and one-time model downloads (~15 GB)
- CPU processing is slow but free
- Ollama base URL is validated to local hosts in `config.py`
