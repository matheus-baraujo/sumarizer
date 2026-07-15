from __future__ import annotations

RPG_SESSION_PROMPT = """You are summarizing a tabletop RPG session transcript in English.

Produce a structured markdown summary with these sections:

## Narrative Summary
Brief overview of what happened in the session.

## By Character / Player
For each speaker, list key actions, dialogue, and decisions.

## Decisions and Consequences
Important choices made and their immediate effects.

## Hooks for Next Session
Open threads, cliffhangers, and unresolved plot points.

## Names and Terms
Proper nouns, locations, items, and terminology mentioned.

Keep facts grounded in the transcript. Do not invent events.
"""

PROJECT_MEETING_PROMPT = """You are summarizing a project meeting transcript in English.

Produce a structured markdown summary with these sections:

## Overview
One paragraph summary of the meeting.

## Discussion Points
Main topics discussed.

## Decisions Made
Concrete decisions and owners if mentioned.

## Action Items
Tasks, responsible parties, and deadlines if stated.

## Open Questions
Unresolved items needing follow-up.

Keep facts grounded in the transcript. Do not invent content.
"""

PROMPTS: dict[str, str] = {
    "rpg_session": RPG_SESSION_PROMPT,
    "project_meeting": PROJECT_MEETING_PROMPT,
}

PARTIAL_SUMMARY_PROMPT = """Summarize this portion of a session transcript.
Focus on key events, speaker actions, and decisions.
Output concise bullet points in markdown.
"""

FINAL_MERGE_PROMPT = """Merge the following partial summaries into one cohesive final summary.
Use the same section structure as requested in the original task.
Remove duplication and preserve chronological flow where helpful.
"""
