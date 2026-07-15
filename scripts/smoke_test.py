#!/usr/bin/env python3
"""Environment smoke test for Sumarizer."""

from __future__ import annotations

import sys
import time
import wave
from pathlib import Path

import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))


def _make_test_wav(path: Path, seconds: float = 2.0) -> Path:
    rate = 16_000
    t = np.linspace(0, seconds, int(rate * seconds), endpoint=False)
    # Amplitude-modulated tone mimics speech-like energy for VAD
    envelope = 0.5 + 0.5 * np.sin(2 * np.pi * 3 * t)
    audio = (0.3 * envelope * np.sin(2 * np.pi * 220 * t) * 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(audio.tobytes())
    return path


def main() -> int:
    from sumarizer.audio.devices import list_devices
    from sumarizer.config import get_settings
    from sumarizer.pipeline.summarize import _generate, check_ollama_available

    settings = get_settings()
    print("=== Sumarizer Smoke Test ===")
    print(f"Project root: {PROJECT_ROOT}")
    print(f"Whisper model: {settings.whisper_model} ({settings.device})")

    devices = list_devices()
    print(f"Audio devices: {len(devices)} found")
    for d in devices[:5]:
        print(f"  - [{d.index}] {d.name} ({d.kind})")

    if not check_ollama_available():
        print("FAIL: Ollama not reachable at", settings.ollama_base_url)
        return 1
    print("OK: Ollama reachable")

    start = time.time()
    summary = _generate(
        settings.ollama_model,
        "Reply with one short sentence.",
        "The adventurers opened a cursed door.",
    )
    elapsed = time.time() - start
    print(f"OK: Ollama generate ({elapsed:.1f}s): {summary[:120]}...")

    token_ok = bool(settings.hf_token) and not settings.hf_token.startswith("hf_seu")
    if not token_ok:
        print("SKIP: WhisperX diarization (HF_TOKEN not configured)")
        print("Smoke test partial pass — set HF_TOKEN in .env.local for full pipeline test")
        return 0

    test_wav = _make_test_wav(PROJECT_ROOT / "sessions" / "_smoke" / "test.wav")
    print(f"Created test WAV: {test_wav}")

    try:
        from sumarizer.pipeline.transcribe import transcribe_audio

        start = time.time()
        transcript = transcribe_audio(test_wav)
        elapsed = time.time() - start
        print(f"OK: WhisperX ({elapsed:.1f}s), segments: {len(transcript.segments)}")
        if transcript.segments:
            print(f"  Sample: {transcript.segments[0].text[:80]}")
        else:
            print("  Note: no segments (synthetic audio may not trigger VAD)")
    except Exception as exc:
        print(f"FAIL: WhisperX — {exc}")
        return 1

    print("=== All smoke tests passed ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
