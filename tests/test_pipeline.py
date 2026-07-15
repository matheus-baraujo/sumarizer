from __future__ import annotations

import json

from sumarizer.models.session import Segment, Transcript, transcript_from_whisperx


def test_transcript_readable():
    t = Transcript(
        segments=[
            Segment(speaker="SPEAKER_00", start=0, end=5, text="Hello world"),
            Segment(speaker="SPEAKER_01", start=5, end=10, text="Hi there"),
        ]
    )
    text = t.to_readable({"SPEAKER_00": "DM"})
    assert "DM [00:00]" in text
    assert "SPEAKER_01 [00:05]" in text


def test_transcript_srt():
    t = Transcript(
        segments=[Segment(speaker="SPEAKER_00", start=1.5, end=3.0, text="Test")]
    )
    srt = t.to_srt()
    assert "00:00:01,500 --> 00:00:03,000" in srt
    assert "[SPEAKER_00] Test" in srt


def test_transcript_from_whisperx():
    result = {
        "language": "en",
        "segments": [
            {"speaker": "SPEAKER_00", "start": 0.0, "end": 2.0, "text": " Hello "},
        ],
    }
    t = transcript_from_whisperx(result)
    assert len(t.segments) == 1
    assert t.segments[0].text == "Hello"


def test_ollama_url_validation():
    import pytest
    from sumarizer.config import Settings

    with pytest.raises(ValueError):
        Settings(OLLAMA_BASE_URL="https://api.openai.com/v1")

    s = Settings(OLLAMA_BASE_URL="http://127.0.0.1:11434")
    assert s.ollama_base_url == "http://127.0.0.1:11434"


def test_split_text_chunks():
    from sumarizer.pipeline.summarize import _split_text

    text = "line\n" * 5000
    chunks = _split_text(text, 1000)
    assert len(chunks) > 1
    assert all(len(c) <= 1100 for c in chunks)


def test_session_metadata_roundtrip(tmp_path):
    from sumarizer.models.session import Session, SessionMetadata, SessionStatus

    meta = SessionMetadata(id="test123", title="Test Session", status=SessionStatus.RECORDED)
    session = Session(metadata=meta)
    session.save_metadata(tmp_path)

    loaded = Session.load_metadata(tmp_path / "sessions" / "test123")
    assert loaded.id == "test123"
    assert loaded.title == "Test Session"

    raw = json.loads((tmp_path / "sessions" / "test123" / "session.json").read_text())
    assert "metadata" not in raw
    assert raw["id"] == "test123"


def test_session_metadata_legacy_format(tmp_path):
    import json

    from sumarizer.models.session import Session, SessionStatus

    legacy = {
        "metadata": {
            "id": "legacy123",
            "title": "Legacy Session",
            "status": "recorded",
            "duration_seconds": 100.0,
            "audio_path": "sessions/legacy123/recording.wav",
            "speaker_names": {},
            "profile": "rpg_session",
        },
        "transcript": None,
        "summary": None,
    }
    session_dir = tmp_path / "sessions" / "legacy123"
    session_dir.mkdir(parents=True)
    (session_dir / "session.json").write_text(json.dumps(legacy, indent=2), encoding="utf-8")

    loaded = Session.load_metadata(session_dir)
    assert loaded.id == "legacy123"
    assert loaded.title == "Legacy Session"
    assert loaded.status == SessionStatus.RECORDED
