from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import whisperx
from whisperx.diarize import DiarizationPipeline, assign_word_speakers

from sumarizer.config import PROJECT_ROOT, get_settings
from sumarizer.models.session import Session, SessionMetadata, SessionStatus, Transcript, transcript_from_whisperx


ProgressCallback = Callable[[str, float], None]


class TranscriptionError(Exception):
    pass


def _whisper_language(code: str | None) -> str | None:
    """Map UI/config language to WhisperX (None = auto-detect)."""
    if code is None or code.strip() == "" or code.strip().lower() == "auto":
        return None
    return code.strip().lower()


def _resolve_language(session: Session | None) -> str | None:
    settings = get_settings()
    if session is not None and session.metadata.language:
        return _whisper_language(session.metadata.language)
    return _whisper_language(settings.language)


def transcribe_audio(
    audio_path: Path,
    session: Session | None = None,
    on_progress: ProgressCallback | None = None,
) -> Transcript:
    settings = get_settings()
    if not settings.hf_token or settings.hf_token.startswith("hf_seu"):
        raise TranscriptionError(
            "HF_TOKEN missing or placeholder. Set it in .env.local"
        )

    language = _resolve_language(session)

    def report(stage: str, pct: float) -> None:
        if on_progress:
            on_progress(stage, pct)

    report("loading_model", 0.05)
    model = whisperx.load_model(
        settings.whisper_model,
        settings.device,
        compute_type=settings.compute_type,
        language=language,
    )

    report("loading_audio", 0.15)
    audio = whisperx.load_audio(str(audio_path))

    report("transcribing", 0.25)
    result: dict[str, Any] = model.transcribe(
        audio,
        batch_size=settings.batch_size,
        language=language,
    )

    report("aligning", 0.55)
    align_fallback = language or "en"
    align_model, metadata = whisperx.load_align_model(
        language_code=result.get("language", align_fallback),
        device=settings.device,
    )
    result = whisperx.align(
        result["segments"],
        align_model,
        metadata,
        audio,
        settings.device,
        return_char_alignments=False,
    )

    report("diarizing", 0.75)
    diarize_model = DiarizationPipeline(
        token=settings.hf_token,
        device=settings.device,
    )
    diarize_segments = diarize_model(
        audio,
        min_speakers=settings.min_speakers,
        max_speakers=settings.max_speakers,
    )
    result = assign_word_speakers(diarize_segments, result)

    report("done", 1.0)
    transcript = transcript_from_whisperx(result)

    if session:
        _persist_transcript(session, transcript)

    return transcript


def _persist_transcript(session: Session, transcript: Transcript) -> None:
    session_dir = PROJECT_ROOT / session.metadata.directory
    session_dir.mkdir(parents=True, exist_ok=True)

    json_path = session_dir / "transcript.json"
    json_path.write_text(transcript.model_dump_json(indent=2), encoding="utf-8")

    txt_path = session_dir / "transcript.txt"
    txt_path.write_text(
        transcript.to_readable(session.metadata.speaker_names),
        encoding="utf-8",
    )

    srt_path = session_dir / "transcript.srt"
    srt_path.write_text(
        transcript.to_srt(session.metadata.speaker_names),
        encoding="utf-8",
    )

    session.transcript = transcript
    session.metadata.status = SessionStatus.TRANSCRIBED
    session.save_metadata(PROJECT_ROOT)


def load_transcript(session_dir: Path) -> Transcript:
    path = session_dir / "transcript.json"
    if not path.exists():
        raise FileNotFoundError(f"Transcript not found: {path}")
    return Transcript.model_validate_json(path.read_text(encoding="utf-8"))


def process_session(
    session_id: str,
    on_progress: ProgressCallback | None = None,
) -> Session:
    session_dir = PROJECT_ROOT / "sessions" / session_id
    meta = Session.load_metadata(session_dir)
    session = Session(metadata=meta)

    if not meta.audio_path:
        raise TranscriptionError("Session has no audio file")

    audio_path = PROJECT_ROOT / meta.audio_path
    if not audio_path.exists():
        raise TranscriptionError(f"Audio file missing: {audio_path}")

    meta.status = SessionStatus.PROCESSING
    session.save_metadata(PROJECT_ROOT)

    try:
        transcribe_audio(audio_path, session=session, on_progress=on_progress)
    except Exception as exc:
        meta.status = SessionStatus.ERROR
        meta.error_message = str(exc)
        session.save_metadata(PROJECT_ROOT)
        raise

    return session


def export_transcript_bundle(session: Session) -> dict[str, Path]:
    session_dir = PROJECT_ROOT / session.metadata.directory
    paths = {
        "json": session_dir / "transcript.json",
        "txt": session_dir / "transcript.txt",
        "srt": session_dir / "transcript.srt",
    }
    return {k: v for k, v in paths.items() if v.exists()}
