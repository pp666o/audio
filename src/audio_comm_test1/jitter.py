from __future__ import annotations

import math
from dataclasses import dataclass

from .packet import FLAG_EOS, MediaPacket


@dataclass
class JitterStats:
    pushed: int = 0
    duplicates: int = 0
    late: int = 0
    played: int = 0
    concealed: int = 0
    underruns: int = 0
    jitter_ms: float = 0.0
    average_network_delay_ms: float = 0.0
    _delay_samples: int = 0


class AdaptiveJitterBuffer:
    def __init__(
        self,
        frame_duration_ms: int,
        initial_prefill_frames: int = 3,
        max_prefill_frames: int = 8,
        start_sequence: int = 1,
    ):
        self.frame_duration_ms = frame_duration_ms
        self.initial_prefill_frames = initial_prefill_frames
        self.max_prefill_frames = max_prefill_frames
        self.start_sequence = start_sequence
        self.prefill_frames = initial_prefill_frames
        self.stats = JitterStats()
        self._buffer: dict[int, MediaPacket] = {}
        self._expected_sequence: int | None = None
        self._playout_started = False
        self._last_delay_ms: float | None = None
        self._eos_sequence: int | None = None

    def push(self, packet: MediaPacket, arrival_time_ms: int) -> None:
        self.stats.pushed += 1
        if self._expected_sequence is not None and packet.sequence < self._expected_sequence:
            self.stats.late += 1
            return
        if packet.sequence in self._buffer:
            self.stats.duplicates += 1
            return

        network_delay_ms = max(0.0, arrival_time_ms - packet.send_time_ms)
        self.stats._delay_samples += 1
        count = self.stats._delay_samples
        self.stats.average_network_delay_ms += (network_delay_ms - self.stats.average_network_delay_ms) / count

        if self._last_delay_ms is not None:
            variation = abs(network_delay_ms - self._last_delay_ms)
            self.stats.jitter_ms += (variation - self.stats.jitter_ms) / 16.0
            dynamic = self.initial_prefill_frames + math.ceil(self.stats.jitter_ms / max(1, self.frame_duration_ms))
            self.prefill_frames = min(self.max_prefill_frames, max(self.initial_prefill_frames, dynamic))
        self._last_delay_ms = network_delay_ms

        self._buffer[packet.sequence] = packet
        if packet.flags & FLAG_EOS:
            self._eos_sequence = packet.sequence

    def ready(self) -> bool:
        if self._playout_started:
            return True
        return len(self._buffer) >= self.prefill_frames

    def pop(self) -> tuple[MediaPacket | None, bool]:
        if not self._playout_started:
            if not self.ready():
                return None, False
            self._expected_sequence = self.start_sequence
            self._playout_started = True

        assert self._expected_sequence is not None
        packet = self._buffer.pop(self._expected_sequence, None)
        concealed = packet is None
        if concealed:
            self.stats.concealed += 1
            self.stats.underruns += 1
        else:
            self.stats.played += 1

        self._expected_sequence += 1
        return packet, concealed

    def completed(self) -> bool:
        if self._eos_sequence is None or self._expected_sequence is None:
            return False
        return self._expected_sequence > self._eos_sequence

    def depth(self) -> int:
        return len(self._buffer)
