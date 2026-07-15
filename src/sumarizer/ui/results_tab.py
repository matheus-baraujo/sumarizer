from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from sumarizer.models.session import Session, SessionStatus
from sumarizer.ui.theme import (
    PRIMARY_BTN,
    SECONDARY_BTN,
    TEXT_MUTED,
    TEXT_PRIMARY,
    status_color,
)


class ResultsTab(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_process: Callable[[], None],
        on_export: Callable[[], None],
        on_rename_speaker: Callable[[str, str], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_process = on_process
        self._on_export = on_export
        self._on_rename_speaker = on_rename_speaker
        self._session: Session | None = None

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        top.grid_columnconfigure(2, weight=1)

        self.process_btn = ctk.CTkButton(
            top, text="Process", command=self._on_process, **PRIMARY_BTN
        )
        self.process_btn.grid(row=0, column=0, padx=5)
        self.export_btn = ctk.CTkButton(
            top, text="Export", command=self._on_export, **SECONDARY_BTN
        )
        self.export_btn.grid(row=0, column=1, padx=5)

        self.progress = ctk.CTkProgressBar(top)
        self.progress.grid(row=0, column=2, padx=10, sticky="ew")
        self.progress.set(0)
        self.progress_label = ctk.CTkLabel(top, text="", text_color=TEXT_MUTED)
        self.progress_label.grid(row=0, column=3, padx=5)

        rename_frame = ctk.CTkFrame(self, fg_color="transparent")
        rename_frame.grid(row=1, column=0, sticky="ew", padx=10, pady=5)
        ctk.CTkLabel(rename_frame, text="Rename speaker", text_color=TEXT_MUTED).grid(
            row=0, column=0, padx=5
        )
        self.from_entry = ctk.CTkEntry(rename_frame, placeholder_text="SPEAKER_00", width=120)
        self.from_entry.grid(row=0, column=1, padx=5)
        self.to_entry = ctk.CTkEntry(rename_frame, placeholder_text="DM", width=120)
        self.to_entry.grid(row=0, column=2, padx=5)
        self.apply_btn = ctk.CTkButton(
            rename_frame, text="Apply", command=self._apply_rename, width=80, **SECONDARY_BTN
        )
        self.apply_btn.grid(row=0, column=3, padx=5)

        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=2, column=0, sticky="nsew", padx=10, pady=10)
        self.transcript_box = ctk.CTkTextbox(self.tabs.add("Transcript"))
        self.transcript_box.pack(fill="both", expand=True)
        self.summary_box = ctk.CTkTextbox(self.tabs.add("Summary"))
        self.summary_box.pack(fill="both", expand=True)

        info = ctk.CTkFrame(self, fg_color="transparent")
        info.grid(row=3, column=0, sticky="ew", padx=12, pady=8)
        self.info_title = ctk.CTkLabel(info, text="No session selected", anchor="w", text_color=TEXT_PRIMARY)
        self.info_title.pack(side="left")
        self.info_sep1 = ctk.CTkLabel(info, text="  ·  ", text_color=TEXT_MUTED)
        self.info_sep1.pack(side="left")
        self.info_status = ctk.CTkLabel(info, text="", anchor="w", text_color=TEXT_MUTED)
        self.info_status.pack(side="left")
        self.info_sep2 = ctk.CTkLabel(info, text="  ·  ", text_color=TEXT_MUTED)
        self.info_sep2.pack(side="left")
        self.info_duration = ctk.CTkLabel(info, text="", anchor="w", text_color=TEXT_MUTED)
        self.info_duration.pack(side="left")

        self.pack(fill="both", expand=True)

    def load_session(self, session: Session) -> None:
        self._session = session
        meta = session.metadata

        self.info_title.configure(text=meta.title, text_color=TEXT_PRIMARY)
        self.info_status.configure(text=meta.status.value, text_color=status_color(meta.status))
        self.info_duration.configure(
            text=f"{meta.duration_seconds:.0f}s", text_color=TEXT_MUTED
        )

        transcript_text = ""
        if session.transcript:
            transcript_text = session.transcript.to_readable(meta.speaker_names)
        elif meta.status == SessionStatus.RECORDED:
            transcript_text = "Recording ready — click Process to transcribe and summarize."

        self.transcript_box.delete("1.0", "end")
        if transcript_text:
            self.transcript_box.insert("1.0", transcript_text)

        summary_text = session.summary.content if session.summary else ""
        self.summary_box.delete("1.0", "end")
        if summary_text:
            self.summary_box.insert("1.0", summary_text)

        self.tabs.set("Transcript" if transcript_text else "Summary")

        can_process = meta.status in {
            SessionStatus.RECORDED,
            SessionStatus.ERROR,
            SessionStatus.TRANSCRIBED,
        }
        self.process_btn.configure(state="normal" if can_process else "disabled")

    def set_processing(self, active: bool, pct: float, message: str) -> None:
        self.progress.set(max(0.0, min(1.0, pct)))
        self.progress_label.configure(text=message, text_color=TEXT_MUTED)
        state = "disabled" if active else "normal"
        self.process_btn.configure(state=state)

    def _apply_rename(self) -> None:
        from_id = self.from_entry.get().strip()
        to_name = self.to_entry.get().strip()
        if from_id and to_name:
            self._on_rename_speaker(from_id, to_name)
