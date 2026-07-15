from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sumarizer.audio.devices import format_device_label, list_devices
from sumarizer.config import PROJECT_ROOT, SESSIONS_DIR, get_settings
from sumarizer.models.session import Session
from sumarizer.pipeline.summarize import check_ollama_available, summarize_session
from sumarizer.pipeline.transcribe import process_session, transcribe_audio
from sumarizer.storage import list_sessions, rename_speaker, run_full_pipeline


def _print_progress(stage: str, pct: float) -> None:
    bar_len = 30
    filled = int(bar_len * pct)
    bar = "#" * filled + "-" * (bar_len - filled)
    print(f"\r[{bar}] {stage} ({pct * 100:.0f}%)", end="", flush=True)
    if pct >= 1.0:
        print()


def cmd_devices(_: argparse.Namespace) -> int:
    devices = list_devices()
    if not devices:
        print("No input devices found.")
        return 1
    for device in devices:
        print(format_device_label(device))
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    from sumarizer.audio.capture import AudioRecorder
    from sumarizer.audio.devices import list_devices

    devices = {d.index: d for d in list_devices()}
    loopback = devices.get(args.loopback) if args.loopback is not None else None
    mic = devices.get(args.mic) if args.mic is not None else None

    recorder = AudioRecorder(loopback=loopback, mic=mic)
    print(f"Recording '{args.title}' — press Enter to stop...")
    session = recorder.start(title=args.title)
    input()
    path = recorder.stop()
    print(f"Saved: {path}")
    print(f"Session ID: {session.metadata.id}")
    return 0


def cmd_transcribe(args: argparse.Namespace) -> int:
    audio = Path(args.audio)
    if not audio.exists():
        print(f"File not found: {audio}")
        return 1

    transcript = transcribe_audio(audio, on_progress=_print_progress)
    out_dir = audio.parent
    (out_dir / "transcript.json").write_text(
        transcript.model_dump_json(indent=2), encoding="utf-8"
    )
    (out_dir / "transcript.txt").write_text(
        transcript.to_readable(), encoding="utf-8"
    )
    print(f"Transcript saved to {out_dir}")
    return 0


def cmd_process(args: argparse.Namespace) -> int:
    session = process_session(args.session_id, on_progress=_print_progress)
    print(f"Transcribed session: {session.metadata.id}")
    return 0


def cmd_summarize(args: argparse.Namespace) -> int:
    session_dir = PROJECT_ROOT / "sessions" / args.session_id
    meta = Session.load_metadata(session_dir)
    session = Session(metadata=meta)
    summarize_session(session, on_progress=_print_progress)
    print(f"Summary: {session.metadata.summary_path()}")
    return 0


def cmd_pipeline(args: argparse.Namespace) -> int:
    run_full_pipeline(args.session_id, on_progress=_print_progress)
    print(f"Pipeline complete for {args.session_id}")
    return 0


def cmd_list(_: argparse.Namespace) -> int:
    sessions = list_sessions()
    if not sessions:
        print("No sessions found.")
        return 0
    for meta in sessions:
        print(f"{meta.id}  [{meta.status.value}]  {meta.title}  ({meta.duration_seconds:.0f}s)")
    return 0


def cmd_rename_speaker(args: argparse.Namespace) -> int:
    rename_speaker(args.session_id, args.from_id, args.to_name)
    print(f"Renamed {args.from_id} -> {args.to_name}")
    return 0


def cmd_check(_: argparse.Namespace) -> int:
    settings = get_settings()
    ok = True

    print(f"Python env: OK")
    print(f"Whisper model: {settings.whisper_model} ({settings.device})")
    print(f"HF token set: {'yes' if settings.hf_token and not settings.hf_token.startswith('hf_seu') else 'NO'}")
    print(f"Ollama: {'running' if check_ollama_available() else 'NOT RUNNING'}")
    print(f"Sessions dir: {SESSIONS_DIR}")

    if not check_ollama_available():
        ok = False
    if not settings.hf_token or settings.hf_token.startswith("hf_seu"):
        ok = False

    return 0 if ok else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sumarizer", description="Sumarizer CLI")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("devices", help="List audio devices").set_defaults(func=cmd_devices)
    sub.add_parser("list", help="List sessions").set_defaults(func=cmd_list)
    sub.add_parser("check", help="Check environment").set_defaults(func=cmd_check)

    record = sub.add_parser("record", help="Record audio until Enter")
    record.add_argument("--title", default="RPG Session")
    record.add_argument("--loopback", type=int, default=None)
    record.add_argument("--mic", type=int, default=None)
    record.set_defaults(func=cmd_record)

    transcribe = sub.add_parser("transcribe", help="Transcribe a WAV file")
    transcribe.add_argument("audio")
    transcribe.set_defaults(func=cmd_transcribe)

    process = sub.add_parser("process", help="Transcribe a session by ID")
    process.add_argument("session_id")
    process.set_defaults(func=cmd_process)

    summarize = sub.add_parser("summarize", help="Summarize a transcribed session")
    summarize.add_argument("session_id")
    summarize.set_defaults(func=cmd_summarize)

    pipeline = sub.add_parser("pipeline", help="Transcribe + summarize a session")
    pipeline.add_argument("session_id")
    pipeline.set_defaults(func=cmd_pipeline)

    rename = sub.add_parser("rename-speaker", help="Rename a speaker label")
    rename.add_argument("session_id")
    rename.add_argument("from_id")
    rename.add_argument("to_name")
    rename.set_defaults(func=cmd_rename_speaker)

    return parser


def main(argv: list[str] | None = None) -> int:
    get_settings()
    parser = build_parser()
    args = parser.parse_args(argv)
    if not hasattr(args, "func"):
        parser.print_help()
        return 1
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
