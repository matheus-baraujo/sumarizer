from __future__ import annotations

import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from sumarizer.audio.capture import AudioRecorder
from sumarizer.audio.devices import list_devices
from sumarizer.config import PROJECT_ROOT, get_settings
from sumarizer.storage import export_session, list_sessions, load_session, run_full_pipeline
from sumarizer.ui.record_tab import RecordTab
from sumarizer.ui.results_tab import ResultsTab
from sumarizer.ui.theme import (
    ACCENT,
    BG_HOVER,
    BG_SELECTED,
    BG_SIDEBAR,
    SECONDARY_BTN,
    TEXT_MUTED,
    TEXT_PRIMARY,
    apply_theme,
    status_bar_color,
    status_color,
)


class SumarizerApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Sumarizer - session recorder")
        self.geometry("1100x720")

        self._recorder: AudioRecorder | None = None
        self._current_session_id: str | None = None
        self._processing = False
        self._session_rows: dict[str, ctk.CTkFrame] = {}

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._build_sidebar()
        self._build_main_area()
        self.refresh_sessions()

        self.bind("<Control-r>", lambda _: self._shortcut_record())
        self.bind("<Control-s>", lambda _: self._shortcut_stop())

    def _shortcut_record(self) -> None:
        if not self._recorder or not self._recorder.is_recording:
            self.record_tab._toggle_record()

    def _shortcut_stop(self) -> None:
        if self._recorder and self._recorder.is_recording:
            self.stop_recording()
            self.record_tab.set_recording_state(False)

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=240, fg_color=BG_SIDEBAR, corner_radius=8)
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(8, 4), pady=8)
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(2, weight=1)
        sidebar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="Sessions",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).grid(row=0, column=0, padx=12, pady=(12, 8), sticky="w")

        self.session_list = ctk.CTkScrollableFrame(sidebar, fg_color=BG_SIDEBAR)
        self.session_list.grid(row=2, column=0, sticky="nsew", padx=8, pady=4)

        refresh_btn = ctk.CTkButton(
            sidebar, text="Refresh", command=self.refresh_sessions, **SECONDARY_BTN
        )
        refresh_btn.grid(row=3, column=0, padx=12, pady=12, sticky="ew")

    def _build_main_area(self) -> None:
        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)

        record_frame = self.tabs.add("Record")
        record_frame.grid_columnconfigure(0, weight=1)
        record_frame.grid_rowconfigure(0, weight=1)

        results_frame = self.tabs.add("Results")
        results_frame.grid_columnconfigure(0, weight=1)
        results_frame.grid_rowconfigure(0, weight=1)

        self.record_tab = RecordTab(
            record_frame,
            on_start=self.start_recording,
            on_stop=self.stop_recording,
            on_pause=self.pause_recording,
            on_resume=self.resume_recording,
        )
        self.results_tab = ResultsTab(
            results_frame,
            on_process=self.process_current_session,
            on_export=self.export_current_session,
            on_rename_speaker=self.rename_speaker,
        )

        self.status_label = ctk.CTkLabel(
            self, text="Ready", anchor="w", text_color=TEXT_MUTED
        )
        self.status_label.grid(row=1, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 8))

    def set_status(self, text: str) -> None:
        self.status_label.configure(text=text, text_color=status_bar_color(text))

    def _style_session_row(self, session_id: str, row: ctk.CTkFrame) -> None:
        selected = session_id == self._current_session_id
        if selected:
            row.configure(fg_color=BG_SELECTED, border_width=1, border_color=ACCENT)
        else:
            row.configure(fg_color=BG_SIDEBAR, border_width=0)

    def _highlight_selected_session(self) -> None:
        for sid, row in self._session_rows.items():
            self._style_session_row(sid, row)

    def _bind_row_click(self, widget: ctk.CTkBaseClass, session_id: str) -> None:
        widget.bind("<Button-1>", lambda _e, sid=session_id: self.select_session(sid))

    def refresh_sessions(self) -> None:
        for widget in self.session_list.winfo_children():
            widget.destroy()
        self._session_rows.clear()

        for meta in list_sessions():
            row = ctk.CTkFrame(
                self.session_list,
                corner_radius=8,
                fg_color=BG_SIDEBAR,
                cursor="hand2",
            )
            row.pack(fill="x", pady=3)
            row.grid_columnconfigure(0, weight=1)

            title = ctk.CTkLabel(
                row,
                text=meta.title,
                anchor="w",
                text_color=TEXT_PRIMARY,
                font=ctk.CTkFont(size=13, weight="bold"),
            )
            title.grid(row=0, column=0, sticky="ew", padx=10, pady=(8, 0))

            status = ctk.CTkLabel(
                row,
                text=meta.status.value,
                anchor="w",
                text_color=status_color(meta.status),
                font=ctk.CTkFont(size=12),
            )
            status.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 8))

            for w in (row, title, status):
                self._bind_row_click(w, meta.id)
                w.bind(
                    "<Enter>",
                    lambda _e, r=row, sid=meta.id: r.configure(
                        fg_color=BG_SELECTED if sid == self._current_session_id else BG_HOVER
                    ),
                )
                w.bind(
                    "<Leave>",
                    lambda _e, sid=meta.id, r=row: self._style_session_row(sid, r),
                )

            self._session_rows[meta.id] = row

        self._highlight_selected_session()

    def select_session(self, session_id: str) -> None:
        self._current_session_id = session_id
        self._highlight_selected_session()
        try:
            session = load_session(session_id)
        except Exception as exc:
            messagebox.showerror(
                "Failed to load session",
                f"Could not load session '{session_id}':\n{exc}",
            )
            self.set_status(f"Error loading session: {session_id}")
            return
        self.results_tab.load_session(session)
        self.tabs.set("Results")
        self.set_status(f"Selected session: {session.metadata.title}")

    def start_recording(self, title: str, loopback_idx: int | None, mic_idx: int | None) -> None:
        devices = {d.index: d for d in list_devices()}
        loopback = devices.get(loopback_idx) if loopback_idx is not None else None
        mic = devices.get(mic_idx) if mic_idx is not None else None

        self._recorder = AudioRecorder(
            loopback=loopback,
            mic=mic,
            on_level=self.record_tab.update_level,
        )
        session = self._recorder.start(title=title)
        self._current_session_id = session.metadata.id
        session.metadata.profile = self.record_tab.profile
        session.metadata.language = self.record_tab.language
        session.save_metadata(PROJECT_ROOT)
        self.record_tab.set_recording_state(True)
        self.set_status(f"Recording: {session.metadata.title}")

    def stop_recording(self) -> None:
        if not self._recorder:
            return
        path = self._recorder.stop()
        self.record_tab.set_recording_state(False)
        self.refresh_sessions()
        if self._current_session_id:
            self.select_session(self._current_session_id)
        self.set_status(f"Saved recording: {path.name}")

    def pause_recording(self) -> None:
        if self._recorder:
            self._recorder.pause()
            self.record_tab.set_paused(True)

    def resume_recording(self) -> None:
        if self._recorder:
            self._recorder.resume()
            self.record_tab.set_paused(False)

    def process_current_session(self) -> None:
        if not self._current_session_id or self._processing:
            return

        session_id = self._current_session_id
        self._processing = True
        self.results_tab.set_processing(True, 0.0, "Starting...")
        self.set_status("Processing session...")

        def worker() -> None:
            try:
                def progress(stage: str, pct: float) -> None:
                    self.after(0, lambda: self.results_tab.set_processing(True, pct, stage))

                run_full_pipeline(session_id, on_progress=progress)
                self.after(0, lambda: self._on_process_done(session_id, None))
            except Exception as exc:
                self.after(0, lambda: self._on_process_done(session_id, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_process_done(self, session_id: str, error: str | None) -> None:
        self._processing = False
        self.results_tab.set_processing(False, 1.0 if not error else 0.0, error or "Done")
        self.refresh_sessions()
        self.select_session(session_id)
        if error:
            messagebox.showerror("Processing failed", error)
            self.set_status(f"Error: {error}")
        else:
            self.set_status("Processing complete")

    def export_current_session(self) -> None:
        if not self._current_session_id:
            return
        dest = filedialog.askdirectory(initialdir=str(PROJECT_ROOT / "sessions"))
        if not dest:
            return
        try:
            path = export_session(self._current_session_id, Path(dest))
            messagebox.showinfo("Export", f"Exported to:\n{path}")
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc))

    def rename_speaker(self, from_id: str, to_name: str) -> None:
        if not self._current_session_id:
            return
        from sumarizer.storage import rename_speaker

        session = rename_speaker(self._current_session_id, from_id, to_name)
        self.results_tab.load_session(session)


def run_app() -> None:
    get_settings()
    apply_theme()
    app = SumarizerApp()
    app.mainloop()
