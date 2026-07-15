from __future__ import annotations

from collections.abc import Callable

import httpx

from sumarizer.config import PROJECT_ROOT, get_settings
from sumarizer.models.session import Session, SessionStatus, Summary, Transcript
from sumarizer.pipeline.prompts import FINAL_MERGE_PROMPT, PARTIAL_SUMMARY_PROMPT, PROMPTS

ProgressCallback = Callable[[str, float], None]

# Rough char budget per chunk (~3k tokens)
CHUNK_CHAR_LIMIT = 12_000


class SummarizationError(Exception):
    pass


def summarize_transcript(
    transcript: Transcript,
    template: str = "rpg_session",
    on_progress: ProgressCallback | None = None,
) -> Summary:
    settings = get_settings()
    system_prompt = PROMPTS.get(template, PROMPTS["rpg_session"])
    readable = transcript.to_readable()

    if len(readable) <= CHUNK_CHAR_LIMIT:
        content = _generate(settings.ollama_model, system_prompt, readable)
    else:
        content = _summarize_long(readable, system_prompt, settings.ollama_model, on_progress)

    return Summary(template=template, content=content)


def summarize_session(
    session: Session,
    on_progress: ProgressCallback | None = None,
) -> Session:
    if session.transcript is None:
        from sumarizer.pipeline.transcribe import load_transcript

        session_dir = PROJECT_ROOT / session.metadata.directory
        session.transcript = load_transcript(session_dir)

    summary = summarize_transcript(
        session.transcript,
        template=session.metadata.profile,
        on_progress=on_progress,
    )
    session.summary = summary

    summary_path = PROJECT_ROOT / session.metadata.summary_path()
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(summary.content, encoding="utf-8")

    session.metadata.status = SessionStatus.COMPLETED
    session.save_metadata(PROJECT_ROOT)
    return session


def _summarize_long(
    text: str,
    system_prompt: str,
    model: str,
    on_progress: ProgressCallback | None,
) -> str:
    chunks = _split_text(text, CHUNK_CHAR_LIMIT)
    partials: list[str] = []

    for idx, chunk in enumerate(chunks):
        if on_progress:
            on_progress("summarizing", (idx + 1) / (len(chunks) + 1))
        partial = _generate(
            model,
            PARTIAL_SUMMARY_PROMPT,
            chunk,
        )
        partials.append(partial)

    merged_input = "\n\n---\n\n".join(
        f"### Part {i + 1}\n{p}" for i, p in enumerate(partials)
    )
    if on_progress:
        on_progress("merging", 0.95)

    return _generate(
        model,
        f"{system_prompt}\n\n{FINAL_MERGE_PROMPT}",
        merged_input,
    )


def _split_text(text: str, limit: int) -> list[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current: list[str] = []
    current_len = 0

    for line in text.splitlines():
        line_len = len(line) + 1
        if current and current_len + line_len > limit:
            chunks.append("\n".join(current))
            current = [line]
            current_len = line_len
        else:
            current.append(line)
            current_len += line_len

    if current:
        chunks.append("\n".join(current))
    return chunks


def _generate(model: str, system: str, user_content: str) -> str:
    settings = get_settings()
    url = f"{settings.ollama_base_url}/api/generate"
    payload = {
        "model": model,
        "system": system,
        "prompt": user_content,
        "stream": False,
    }

    try:
        with httpx.Client(timeout=600.0) as client:
            response = client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
    except httpx.ConnectError as exc:
        raise SummarizationError(
            "Ollama is not running. Start it and ensure llama3.1:8b is pulled."
        ) from exc
    except httpx.HTTPError as exc:
        raise SummarizationError(f"Ollama request failed: {exc}") from exc

    content = str(data.get("response", "")).strip()
    if not content:
        raise SummarizationError("Ollama returned an empty summary")
    return content


def check_ollama_available() -> bool:
    settings = get_settings()
    try:
        with httpx.Client(timeout=5.0) as client:
            response = client.get(f"{settings.ollama_base_url}/api/tags")
            return response.status_code == 200
    except httpx.HTTPError:
        return False
