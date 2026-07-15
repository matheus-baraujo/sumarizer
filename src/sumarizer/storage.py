from __future__ import annotations

import shutil
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

from sumarizer.config import PROJECT_ROOT, SESSIONS_DIR
from sumarizer.models.session import Session, SessionMetadata
from sumarizer.pipeline.summarize import summarize_session
from sumarizer.pipeline.transcribe import load_transcript, process_session

ProgressCallback = Callable[[str, float], None]


def list_sessions() -> list[SessionMetadata]:
    if not SESSIONS_DIR.exists():
        return []

    sessions: list[SessionMetadata] = []
    for path in sorted(SESSIONS_DIR.iterdir(), reverse=True):
        if not path.is_dir() or path.name.startswith("_"):
            continue
        meta_file = path / "session.json"
        if not meta_file.exists():
            continue
        try:
            sessions.append(Session.load_metadata(path))
        except Exception:
            continue
    return sessions


def load_session(session_id: str) -> Session:
    session_dir = SESSIONS_DIR / session_id
    meta = Session.load_metadata(session_dir)
    session = Session(metadata=meta)

    transcript_path = session_dir / "transcript.json"
    if transcript_path.exists():
        session.transcript = load_transcript(session_dir)

    summary_path = session_dir / "summary.md"
    if summary_path.exists():
        from sumarizer.models.session import Summary

        session.summary = Summary(
            template=meta.profile,
            content=summary_path.read_text(encoding="utf-8"),
        )

    return session


def run_full_pipeline(
    session_id: str,
    on_progress: ProgressCallback | None = None,
) -> Session:
    def wrapped(stage: str, pct: float) -> None:
        if on_progress:
            scaled = pct * 0.7 if stage != "summarizing" else 0.7 + pct * 0.3
            on_progress(stage, scaled)

    session = process_session(session_id, on_progress=wrapped)
    return summarize_session(session, on_progress=on_progress)


def rename_speaker(session_id: str, from_id: str, to_name: str) -> Session:
    session = load_session(session_id)
    session.metadata.speaker_names[from_id] = to_name
    session.save_metadata(PROJECT_ROOT)

    if session.transcript:
        session_dir = SESSIONS_DIR / session_id
        (session_dir / "transcript.txt").write_text(
            session.transcript.to_readable(session.metadata.speaker_names),
            encoding="utf-8",
        )
        (session_dir / "transcript.srt").write_text(
            session.transcript.to_srt(session.metadata.speaker_names),
            encoding="utf-8",
        )

    return session


def export_session(session_id: str, dest: Path) -> Path:
    session_dir = SESSIONS_DIR / session_id
    if not session_dir.exists():
        raise FileNotFoundError(f"Session not found: {session_id}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_dir = dest / f"{session_id}_{timestamp}"
    shutil.copytree(session_dir, export_dir)
    return export_dir


def update_session_profile(session_id: str, profile: str) -> Session:
    session = load_session(session_id)
    session.metadata.profile = profile
    session.save_metadata(PROJECT_ROOT)
    return session
