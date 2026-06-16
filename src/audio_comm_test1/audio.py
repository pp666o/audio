from __future__ import annotations

import math
import struct
import wave
from pathlib import Path


def generate_demo_pcm(sample_rate: int = 8000, duration_s: float = 3.2) -> bytes:
    total_samples = int(sample_rate * duration_s)
    samples: list[int] = []

    for index in range(total_samples):
        t = index / sample_rate
        amplitude = 0.0

        if 0.0 <= t < 0.55:
            envelope = 0.6 + 0.25 * math.sin(2 * math.pi * 2.5 * t)
            amplitude = envelope * (
                0.62 * math.sin(2 * math.pi * 180 * t)
                + 0.21 * math.sin(2 * math.pi * 360 * t)
                + 0.12 * math.sin(2 * math.pi * 540 * t)
            )
        elif 0.55 <= t < 0.75:
            amplitude = 0.0
        elif 0.75 <= t < 1.30:
            local_t = t - 0.75
            envelope = 0.55 + 0.2 * math.sin(2 * math.pi * 3.2 * local_t)
            amplitude = envelope * (
                0.56 * math.sin(2 * math.pi * 210 * local_t)
                + 0.24 * math.sin(2 * math.pi * 420 * local_t)
                + 0.10 * math.sin(2 * math.pi * 700 * local_t)
            )
        elif 1.30 <= t < 1.55:
            local_t = t - 1.30
            amplitude = 0.30 * math.sin(2 * math.pi * 1200 * local_t) * math.sin(2 * math.pi * 4 * local_t)
        elif 1.55 <= t < 1.80:
            amplitude = 0.0
        elif 1.80 <= t < 2.50:
            local_t = t - 1.80
            chirp = 170 + 80 * local_t
            envelope = 0.62 + 0.18 * math.sin(2 * math.pi * 2.1 * local_t)
            amplitude = envelope * (
                0.48 * math.sin(2 * math.pi * chirp * local_t)
                + 0.16 * math.sin(2 * math.pi * 2 * chirp * local_t)
            )
        elif 2.50 <= t < 2.70:
            local_t = t - 2.50
            amplitude = 0.24 * math.sin(2 * math.pi * 1500 * local_t)
        else:
            local_t = t - 2.70
            amplitude = 0.48 * math.sin(2 * math.pi * 200 * local_t) * (0.8 + 0.2 * math.sin(2 * math.pi * 5 * local_t))

        low_noise = 0.015 * math.sin(2 * math.pi * 1731 * t)
        sample = int(max(-1.0, min(1.0, amplitude + low_noise)) * 32767)
        samples.append(sample)

    return struct.pack("<" + "h" * len(samples), *samples)


def read_wav_mono_pcm16(path: str | Path) -> tuple[int, bytes]:
    with wave.open(str(path), "rb") as handle:
        if handle.getnchannels() != 1:
            raise ValueError("Only mono wav files are supported in this demo.")
        if handle.getsampwidth() != 2:
            raise ValueError("Only 16-bit PCM wav files are supported in this demo.")
        sample_rate = handle.getframerate()
        pcm = handle.readframes(handle.getnframes())
    return sample_rate, pcm


def write_wav_mono_pcm16(path: str | Path, sample_rate: int, pcm: bytes) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(target), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        handle.writeframes(pcm)


def frame_pcm(pcm: bytes, samples_per_frame: int) -> list[bytes]:
    frame_bytes = samples_per_frame * 2
    frames = []
    for offset in range(0, len(pcm), frame_bytes):
        frame = pcm[offset : offset + frame_bytes]
        if len(frame) < frame_bytes:
            frame += b"\x00" * (frame_bytes - len(frame))
        frames.append(frame)
    return frames


def pcm_snr_db(reference_pcm: bytes, candidate_pcm: bytes) -> float:
    paired = min(len(reference_pcm), len(candidate_pcm))
    if paired < 2:
        return 0.0

    sample_count = paired // 2
    reference = struct.unpack("<" + "h" * sample_count, reference_pcm[: paired])
    candidate = struct.unpack("<" + "h" * sample_count, candidate_pcm[: paired])

    signal_power = 0.0
    noise_power = 0.0
    for ref, got in zip(reference, candidate):
        signal_power += ref * ref
        delta = ref - got
        noise_power += delta * delta

    if signal_power == 0:
        return 0.0
    if noise_power == 0:
        return 99.0
    return 10.0 * math.log10(signal_power / noise_power)
