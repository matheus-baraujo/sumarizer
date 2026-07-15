# ADR-002: Per-session transcription language (UI over env)

## Status

Accepted

## Context

WhisperX quality improves when the spoken language is known. Forcing a single `LANGUAGE` from `.env` required a restart to switch languages and did not fit mixed use (English RPG vs Portuguese meetings). Passing the string `"auto"` to WhisperX fails validation; native autodetection uses `language=None`.

## Decision

- Expose language on the Record tab: Inglês (`en`), Português (`pt`), Espanhol (`es`), Francês (`fr`), Auto (`auto`).
- Persist choice on `SessionMetadata.language` and prefer it in `transcribe_audio`.
- Map `auto` / empty → `None` for WhisperX `load_model` / `transcribe`.
- Keep optional `LANGUAGE` in config (default `auto`) only as fallback for CLI and sessions without the field.

## Consequences

- No need to set `LANGUAGE` in `.env` for normal GUI use.
- Alignment uses the language returned by WhisperX (never the literal `"auto"`).
- Changing language for an already-recorded session is out of scope (no Results-tab picker yet).
