from __future__ import annotations

from dataclasses import dataclass

import pyaudiowpatch as pyaudio


@dataclass
class AudioDevice:
    index: int
    name: str
    kind: str  # "loopback" | "mic" | "other"
    host_api: str
    max_input_channels: int
    default_sample_rate: float


def _classify_device(name: str, is_loopback: bool) -> str:
    if is_loopback:
        return "loopback"
    lowered = name.lower()
    if any(k in lowered for k in ("microphone", "mic", "input", "headset")):
        return "mic"
    return "other"


def list_devices() -> list[AudioDevice]:
    pa = pyaudio.PyAudio()
    devices: list[AudioDevice] = []
    try:
        wasapi_info = pa.get_host_api_info_by_type(pyaudio.paWASAPI)
        default_out_idx = wasapi_info.get("defaultOutputDevice", -1)

        for i in range(pa.get_device_count()):
            info = pa.get_device_info_by_index(i)
            if int(info.get("maxInputChannels", 0)) < 1:
                continue

            host_api = pa.get_host_api_info_by_index(int(info["hostApi"]))["name"]
            name = str(info["name"])
            is_loopback = i == default_out_idx or "[Loopback]" in name
            kind = _classify_device(name, is_loopback)

            devices.append(
                AudioDevice(
                    index=i,
                    name=name,
                    kind=kind,
                    host_api=host_api,
                    max_input_channels=int(info["maxInputChannels"]),
                    default_sample_rate=float(info["defaultSampleRate"]),
                )
            )
    finally:
        pa.terminate()

    return devices


def list_loopback_devices() -> list[AudioDevice]:
    return [d for d in list_devices() if d.kind == "loopback"]


def list_mic_devices() -> list[AudioDevice]:
    return [d for d in list_devices() if d.kind == "mic"]


def default_loopback_device() -> AudioDevice | None:
    loopbacks = list_loopback_devices()
    return loopbacks[0] if loopbacks else None


def default_mic_device() -> AudioDevice | None:
    mics = list_mic_devices()
    return mics[0] if mics else None


def format_device_label(device: AudioDevice) -> str:
    return f"[{device.index}] {device.name} ({device.kind})"
