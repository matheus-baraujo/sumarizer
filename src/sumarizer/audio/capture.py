from __future__ import annotations

import threading
import time
import uuid
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import numpy as np
import pyaudiowpatch as pyaudio
import soundfile as sf

from sumarizer.audio.devices import AudioDevice, default_loopback_device, default_mic_device
from sumarizer.config import PROJECT_ROOT, SESSIONS_DIR
from sumarizer.models.session import Session, SessionMetadata, SessionStatus

TARGET_SAMPLE_RATE = 16_000


class AudioRecorder:
    """Records system loopback + microphone mixed to mono WAV at 16 kHz."""

    def __init__(
        self,
        loopback: AudioDevice | None = None,
        mic: AudioDevice | None = None,
        on_level: Callable[[float], None] | None = None,
    ) -> None:
        self.loopback = loopback or default_loopback_device()
        self.mic = mic or default_mic_device()
        self.on_level = on_level
        self._pa = pyaudio.PyAudio()
        self._streams: list = []
        self._frames: list[np.ndarray] = []
        self._lock = threading.Lock()
        self._recording = False
        self._paused = False
        self._thread: threading.Thread | None = None
        self._started_at: float | None = None
        self._paused_total = 0.0
        self._pause_started: float | None = None
        self._session: Session | None = None

    @property
    def is_recording(self) -> bool:
        return self._recording

    @property
    def is_paused(self) -> bool:
        return self._paused

    @property
    def session(self) -> Session | None:
        return self._session

    def start(self, title: str | None = None) -> Session:
        if self._recording:
            raise RuntimeError("Already recording")

        session_id = datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:6]
        metadata = SessionMetadata(
            id=session_id,
            title=title or f"Session {session_id}",
            status=SessionStatus.RECORDING,
            loopback_device=self.loopback.name if self.loopback else None,
            mic_device=self.mic.name if self.mic else None,
        )
        self._session = Session(metadata=metadata)
        session_dir = PROJECT_ROOT / metadata.directory
        session_dir.mkdir(parents=True, exist_ok=True)
        self._session.save_metadata(PROJECT_ROOT)

        self._frames = []
        self._recording = True
        self._paused = False
        self._started_at = time.time()
        self._paused_total = 0.0
        self._pause_started = None
        self._thread = threading.Thread(target=self._record_loop, daemon=True)
        self._thread.start()
        return self._session

    def pause(self) -> None:
        if self._recording and not self._paused:
            self._paused = True
            self._pause_started = time.time()

    def resume(self) -> None:
        if self._recording and self._paused:
            if self._pause_started is not None:
                self._paused_total += time.time() - self._pause_started
            self._paused = False
            self._pause_started = None

    def stop(self) -> Path:
        if not self._recording or self._session is None:
            raise RuntimeError("Not recording")

        self._recording = False
        if self._thread:
            self._thread.join(timeout=5)

        duration = self.elapsed_seconds()
        audio_path = PROJECT_ROOT / self._session.metadata.directory / "recording.wav"
        mixed = self._mix_frames()
        sf.write(str(audio_path), mixed, TARGET_SAMPLE_RATE, subtype="PCM_16")

        self._session.metadata.duration_seconds = duration
        self._session.metadata.audio_path = audio_path.relative_to(PROJECT_ROOT).as_posix()
        self._session.metadata.status = SessionStatus.RECORDED
        self._session.save_metadata(PROJECT_ROOT)
        self._cleanup_streams()
        return audio_path

    def elapsed_seconds(self) -> float:
        if self._started_at is None:
            return 0.0
        now = time.time()
        pause_extra = 0.0
        if self._paused and self._pause_started is not None:
            pause_extra = now - self._pause_started
        return max(0.0, now - self._started_at - self._paused_total - pause_extra)

    def _record_loop(self) -> None:
        try:
            streams: list[tuple[str, object, int, int]] = []
            if self.loopback:
                lb_stream, lb_rate, lb_channels = self._open_input(self.loopback.index)
                streams.append(("loopback", lb_stream, lb_rate, lb_channels))
            if self.mic:
                mic_stream, mic_rate, mic_channels = self._open_input(self.mic.index)
                streams.append(("mic", mic_stream, mic_rate, mic_channels))

            if not streams:
                raise RuntimeError("No audio input devices available")

            self._streams = [s[1] for s in streams]
            chunk = 1024

            while self._recording:
                if self._paused:
                    time.sleep(0.05)
                    continue

                chunks: dict[str, np.ndarray] = {}
                for label, stream, sample_rate, channels in streams:
                    data = stream.read(chunk, exception_on_overflow=False)
                    arr = np.frombuffer(data, dtype=np.int16).astype(np.float32)
                    if channels > 1:
                        arr = arr.reshape(-1, channels).mean(axis=1)
                    arr = _resample(arr, sample_rate, TARGET_SAMPLE_RATE)
                    chunks[label] = arr

                if chunks:
                    max_len = max(len(c) for c in chunks.values())
                    mixed = np.zeros(max_len, dtype=np.float32)
                    for arr in chunks.values():
                        padded = np.pad(arr, (0, max_len - len(arr)))
                        mixed += padded
                    mixed /= len(chunks)
                    with self._lock:
                        self._frames.append(mixed.astype(np.float32))
                    if self.on_level:
                        rms = float(np.sqrt(np.mean(mixed**2))) if len(mixed) else 0.0
                        self.on_level(min(1.0, rms / 5000.0))
        except Exception as exc:
            if self._session:
                self._session.metadata.status = SessionStatus.ERROR
                self._session.metadata.error_message = str(exc)
                self._session.save_metadata(PROJECT_ROOT)
            self._recording = False
        finally:
            self._cleanup_streams()

    def _open_input(self, device_index: int) -> tuple[object, int, int]:
        info = self._pa.get_device_info_by_index(device_index)
        channels = min(2, int(info["maxInputChannels"]))
        rate = int(info["defaultSampleRate"])
        stream = self._pa.open(
            format=pyaudio.paInt16,
            channels=channels,
            rate=rate,
            input=True,
            input_device_index=device_index,
            frames_per_buffer=1024,
        )
        return stream, rate, channels

    def _mix_frames(self) -> np.ndarray:
        with self._lock:
            if not self._frames:
                return np.zeros(0, dtype=np.float32)
            audio = np.concatenate(self._frames)
        peak = np.max(np.abs(audio)) or 1.0
        if peak > 1.0:
            audio = audio / peak
        return audio

    def _cleanup_streams(self) -> None:
        for stream in self._streams:
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                pass
        self._streams = []
        self._pa.terminate()


def _resample(data: np.ndarray, src_rate: int, dst_rate: int) -> np.ndarray:
    if src_rate == dst_rate or len(data) == 0:
        return data
    duration = len(data) / src_rate
    target_len = int(duration * dst_rate)
    if target_len <= 0:
        return data
    x_old = np.linspace(0, 1, num=len(data), endpoint=False)
    x_new = np.linspace(0, 1, num=target_len, endpoint=False)
    return np.interp(x_new, x_old, data).astype(np.float32)
