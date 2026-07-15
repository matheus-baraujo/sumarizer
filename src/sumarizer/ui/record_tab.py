from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from sumarizer.audio.devices import list_loopback_devices, list_mic_devices
from sumarizer.ui.theme import (
    ACCENT,
    DANGER_BTN,
    PRIMARY_BTN,
    SECONDARY_BTN,
    TEXT_MUTED,
    TEXT_PRIMARY,
)
from sumarizer.ui.widgets import StyledOptionMenu

_LANGUAGE_OPTIONS: dict[str, str] = {
    "Inglês": "en",
    "Português": "pt",
    "Espanhol": "es",
    "Francês": "fr",
    "Auto": "auto",
}

_PAD_OUTER = 20
_PAD_GUTTER = 8


class RecordTab(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_start: Callable[[str, int | None, int | None], None],
        on_stop: Callable[[], None],
        on_pause: Callable[[], None],
        on_resume: Callable[[], None],
    ) -> None:
        super().__init__(master, fg_color="transparent")
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_pause = on_pause
        self._on_resume = on_resume
        self._recording = False
        self._paused = False
        self._timer_job: str | None = None
        self._elapsed = 0.0

        self.grid_columnconfigure(0, weight=1, uniform="record_cols")
        self.grid_columnconfigure(1, weight=1, uniform="record_cols")

        self._section_label("Session title", row=0, column=0, columnspan=2)
        self.title_entry = ctk.CTkEntry(self, placeholder_text="RPG Session")
        self.title_entry.grid(
            row=1, column=0, columnspan=2, padx=_PAD_OUTER, pady=5, sticky="ew"
        )
        self.title_entry.insert(0, "RPG Session")

        self.profile_var = ctk.StringVar(value="rpg_session")
        self.profile_menu = StyledOptionMenu(
            self,
            variable=self.profile_var,
            values=["rpg_session", "project_meeting"],
        )
        self._field("Profile", self.profile_menu, label_row=2, widget_row=3, column=0)

        self.language_var = ctk.StringVar(value="Auto")
        self.language_menu = StyledOptionMenu(
            self,
            variable=self.language_var,
            values=list(_LANGUAGE_OPTIONS.keys()),
        )
        self._field(
            "Transcription language",
            self.language_menu,
            label_row=2,
            widget_row=3,
            column=1,
        )

        self.loopback_var = ctk.StringVar()
        self.loopback_menu = StyledOptionMenu(
            self, variable=self.loopback_var, values=["Auto"]
        )
        self._field(
            "System audio (loopback)",
            self.loopback_menu,
            label_row=4,
            widget_row=5,
            column=0,
        )

        self.mic_var = ctk.StringVar()
        self.mic_menu = StyledOptionMenu(
            self, variable=self.mic_var, values=["Auto"]
        )
        self._field("Microphone", self.mic_menu, label_row=4, widget_row=5, column=1)

        self.timer_label = ctk.CTkLabel(
            self,
            text="00:00",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=TEXT_PRIMARY,
        )
        self.timer_label.grid(row=6, column=0, columnspan=2, pady=20)

        self.level_bar = ctk.CTkProgressBar(self)
        self.level_bar.grid(
            row=7, column=0, columnspan=2, padx=_PAD_OUTER, sticky="ew"
        )
        self.level_bar.set(0)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=8, column=0, columnspan=2, pady=20)
        self.record_btn = ctk.CTkButton(
            btn_frame, text="Record", command=self._toggle_record, width=120, **PRIMARY_BTN
        )
        self.record_btn.grid(row=0, column=0, padx=8)
        self.pause_btn = ctk.CTkButton(
            btn_frame,
            text="Pause",
            command=self._toggle_pause,
            width=120,
            state="disabled",
            **SECONDARY_BTN,
        )
        self.pause_btn.grid(row=0, column=1, padx=8)

        self._populate_devices()

        self.pack(fill="both", expand=True)

    def _padx_for_column(self, column: int) -> tuple[int, int]:
        if column == 0:
            return (_PAD_OUTER, _PAD_GUTTER)
        return (_PAD_GUTTER, _PAD_OUTER)

    def _section_label(
        self,
        text: str,
        *,
        row: int,
        column: int = 0,
        columnspan: int = 1,
    ) -> None:
        padx: int | tuple[int, int]
        if columnspan == 2:
            padx = _PAD_OUTER
        else:
            padx = self._padx_for_column(column)
        ctk.CTkLabel(
            self,
            text=text.upper(),
            font=ctk.CTkFont(size=12),
            text_color=TEXT_MUTED,
        ).grid(
            row=row,
            column=column,
            columnspan=columnspan,
            padx=padx,
            pady=(20 if row == 0 else 15, 5),
            sticky="w",
        )

    def _field(
        self,
        label: str,
        widget: ctk.CTkBaseClass,
        *,
        label_row: int,
        widget_row: int,
        column: int,
    ) -> None:
        self._section_label(label, row=label_row, column=column)
        widget.grid(
            row=widget_row,
            column=column,
            padx=self._padx_for_column(column),
            pady=5,
            sticky="ew",
        )

    def _populate_devices(self) -> None:
        loopbacks = list_loopback_devices()
        mics = list_mic_devices()

        lb_values = ["Auto"] + [f"[{d.index}] {d.name}" for d in loopbacks]
        mic_values = ["Auto"] + [f"[{d.index}] {d.name}" for d in mics]

        self.loopback_menu.configure(values=lb_values)
        self.mic_menu.configure(values=mic_values)
        self.loopback_var.set("Auto")
        self.mic_var.set("Auto")

    def _parse_device_index(self, value: str) -> int | None:
        if value == "Auto":
            return None
        try:
            return int(value.split("]")[0].replace("[", ""))
        except (ValueError, IndexError):
            return None

    def _toggle_record(self) -> None:
        if not self._recording:
            title = self.title_entry.get().strip() or "RPG Session"
            self._on_start(
                title,
                self._parse_device_index(self.loopback_var.get()),
                self._parse_device_index(self.mic_var.get()),
            )
        else:
            self._on_stop()
            self.set_recording_state(False)

    def _toggle_pause(self) -> None:
        if not self._recording:
            return
        if self._paused:
            self._on_resume()
            self.set_paused(False)
        else:
            self._on_pause()
            self.set_paused(True)

    def set_recording_state(self, recording: bool) -> None:
        self._recording = recording
        if recording:
            self.record_btn.configure(text="Stop", **DANGER_BTN)
            self.timer_label.configure(text_color=ACCENT)
        else:
            self.record_btn.configure(text="Record", **PRIMARY_BTN)
            self.timer_label.configure(text_color=TEXT_PRIMARY)
        self.pause_btn.configure(state="normal" if recording else "disabled")
        if recording:
            self._elapsed = 0.0
            self._tick()
        else:
            if self._timer_job:
                self.after_cancel(self._timer_job)
                self._timer_job = None
            self.set_paused(False)

    def set_paused(self, paused: bool) -> None:
        self._paused = paused
        self.pause_btn.configure(text="Resume" if paused else "Pause")

    def _tick(self) -> None:
        if not self._recording or self._paused:
            if self._recording:
                self._timer_job = self.after(500, self._tick)
            return
        self._elapsed += 0.5
        m, s = divmod(int(self._elapsed), 60)
        self.timer_label.configure(text=f"{m:02d}:{s:02d}")
        self._timer_job = self.after(500, self._tick)

    def update_level(self, level: float) -> None:
        self.level_bar.set(level)

    @property
    def profile(self) -> str:
        return self.profile_var.get()

    @property
    def language(self) -> str:
        return _LANGUAGE_OPTIONS.get(self.language_var.get(), "auto")
