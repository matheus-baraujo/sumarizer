from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from sumarizer.audio.devices import list_loopback_devices, list_mic_devices

_LANGUAGE_OPTIONS: dict[str, str] = {
    "Inglês": "en",
    "Português": "pt",
    "Espanhol": "es",
    "Francês": "fr",
    "Auto": "auto",
}


class RecordTab(ctk.CTkFrame):
    def __init__(
        self,
        master,
        on_start: Callable[[str, int | None, int | None], None],
        on_stop: Callable[[], None],
        on_pause: Callable[[], None],
        on_resume: Callable[[], None],
    ) -> None:
        super().__init__(master)
        self._on_start = on_start
        self._on_stop = on_stop
        self._on_pause = on_pause
        self._on_resume = on_resume
        self._recording = False
        self._paused = False
        self._timer_job: str | None = None
        self._elapsed = 0.0

        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self, text="Session title").grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")
        self.title_entry = ctk.CTkEntry(self, placeholder_text="RPG Session")
        self.title_entry.grid(row=1, column=0, padx=20, pady=5, sticky="ew")
        self.title_entry.insert(0, "RPG Session")

        ctk.CTkLabel(self, text="Profile").grid(row=2, column=0, padx=20, pady=(15, 5), sticky="w")
        self.profile_var = ctk.StringVar(value="rpg_session")
        self.profile_menu = ctk.CTkOptionMenu(
            self, variable=self.profile_var, values=["rpg_session", "project_meeting"]
        )
        self.profile_menu.grid(row=3, column=0, padx=20, pady=5, sticky="ew")

        ctk.CTkLabel(self, text="Transcription language").grid(
            row=4, column=0, padx=20, pady=(15, 5), sticky="w"
        )
        self.language_var = ctk.StringVar(value="Auto")
        self.language_menu = ctk.CTkOptionMenu(
            self, variable=self.language_var, values=list(_LANGUAGE_OPTIONS.keys())
        )
        self.language_menu.grid(row=5, column=0, padx=20, pady=5, sticky="ew")

        ctk.CTkLabel(self, text="System audio (loopback)").grid(
            row=6, column=0, padx=20, pady=(15, 5), sticky="w"
        )
        self.loopback_var = ctk.StringVar()
        self.loopback_menu = ctk.CTkOptionMenu(self, variable=self.loopback_var, values=["Auto"])
        self.loopback_menu.grid(row=7, column=0, padx=20, pady=5, sticky="ew")

        ctk.CTkLabel(self, text="Microphone").grid(row=8, column=0, padx=20, pady=(15, 5), sticky="w")
        self.mic_var = ctk.StringVar()
        self.mic_menu = ctk.CTkOptionMenu(self, variable=self.mic_var, values=["Auto"])
        self.mic_menu.grid(row=9, column=0, padx=20, pady=5, sticky="ew")

        self.timer_label = ctk.CTkLabel(self, text="00:00", font=ctk.CTkFont(size=28, weight="bold"))
        self.timer_label.grid(row=10, column=0, pady=20)

        self.level_bar = ctk.CTkProgressBar(self)
        self.level_bar.grid(row=11, column=0, padx=20, sticky="ew")
        self.level_bar.set(0)

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=12, column=0, pady=20)
        self.record_btn = ctk.CTkButton(btn_frame, text="Record", command=self._toggle_record, width=120)
        self.record_btn.grid(row=0, column=0, padx=8)
        self.pause_btn = ctk.CTkButton(btn_frame, text="Pause", command=self._toggle_pause, width=120, state="disabled")
        self.pause_btn.grid(row=0, column=1, padx=8)

        self._populate_devices()

        self.pack(fill="both", expand=True)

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
        self.record_btn.configure(text="Stop" if recording else "Record")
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
