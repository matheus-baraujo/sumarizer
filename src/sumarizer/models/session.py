from __future__ import annotations

import json
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class SessionStatus(str, Enum):
    RECORDING = "recording"
    RECORDED = "recorded"
    PROCESSING = "processing"
    TRANSCRIBED = "transcribed"
    COMPLETED = "completed"
    ERROR = "error"


class Segment(BaseModel):
    speaker: str
    start: float
    end: float
    text: str


class Transcript(BaseModel):
    language: str = "en"
    segments: list[Segment] = Field(default_factory=list)

    def to_readable(self, speaker_names: dict[str, str] | None = None) -> str:
        names = speaker_names or {}
        lines: list[str] = []
        for seg in self.segments:
            label = names.get(seg.speaker, seg.speaker)
            ts = _format_timestamp(seg.start)
            lines.append(f"{label} [{ts}]: {seg.text.strip()}")
        return "\n".join(lines)

    def to_srt(self, speaker_names: dict[str, str] | None = None) -> str:
        names = speaker_names or {}
        blocks: list[str] = []
        for idx, seg in enumerate(self.segments, start=1):
            label = names.get(seg.speaker, seg.speaker)
            blocks.append(
                f"{idx}\n"
                f"{_format_srt_time(seg.start)} --> {_format_srt_time(seg.end)}\n"
                f"[{label}] {seg.text.strip()}\n"
            )
        return "\n".join(blocks)


class Summary(BaseModel):
    template: str = "rpg_session"
    content: str
    created_at: datetime = Field(default_factory=datetime.now)


class SessionMetadata(BaseModel):
    id: str
    title: str
    created_at: datetime = Field(default_factory=datetime.now)
    status: SessionStatus = SessionStatus.RECORDED
    duration_seconds: float = 0.0
    audio_path: str | None = None
    loopback_device: str | None = None
    mic_device: str | None = None
    speaker_names: dict[str, str] = Field(default_factory=dict)
    profile: str = "rpg_session"
    language: str = "auto"
    error_message: str | None = None

    @property
    def directory(self) -> Path:
        return Path("sessions") / self.id

    def transcript_path(self) -> Path:
        return self.directory / "transcript.json"

    def summary_path(self) -> Path:
        return self.directory / "summary.md"


class Session(BaseModel):
    metadata: SessionMetadata
    transcript: Transcript | None = None
    summary: Summary | None = None

    def save_metadata(self, base_dir: Path) -> Path:
        path = base_dir / self.metadata.directory / "session.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.metadata.model_dump_json(indent=2), encoding="utf-8")
        return path

    @classmethod
    def load_metadata(cls, session_dir: Path) -> SessionMetadata:
        raw = json.loads((session_dir / "session.json").read_text(encoding="utf-8"))
        if "metadata" in raw:
            return SessionMetadata.model_validate(raw["metadata"])
        return SessionMetadata.model_validate(raw)


def _format_timestamp(seconds: float) -> str:
    total = int(seconds)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _format_srt_time(seconds: float) -> str:
    total_ms = int(seconds * 1000)
    h, rem = divmod(total_ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def transcript_from_whisperx(result: dict[str, Any]) -> Transcript:
    segments: list[Segment] = []
    for item in result.get("segments", []):
        speaker = item.get("speaker") or "SPEAKER_00"
        segments.append(
            Segment(
                speaker=speaker,
                start=float(item.get("start", 0)),
                end=float(item.get("end", 0)),
                text=str(item.get("text", "")).strip(),
            )
        )
    return Transcript(language=result.get("language", "en"), segments=segments)
