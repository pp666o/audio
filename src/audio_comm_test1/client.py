from __future__ import annotations

import json
import socket
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from .audio import frame_pcm, write_wav_mono_pcm16
from .codec import MuLawCodec
from .jitter import AdaptiveJitterBuffer
from .packet import FLAG_EOS, FLAG_SILENCE, MediaPacket, participant_id


@dataclass
class SenderMetrics:
    frames_sent: int = 0
    bytes_sent: int = 0
    silence_frames: int = 0


@dataclass
class ReceiverMetrics:
    frames_decoded: int
    frames_concealed: int
    jitter_ms: float
    average_network_delay_ms: float
    underruns: int
    late_packets: int
    duplicates: int
    output_path: str


class UDPControlClient:
    def __init__(self, server_host: str, server_port: int):
        self.server_addr = (server_host, server_port)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(1.0)

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass

    def register(self, room: str, participant: str) -> None:
        message = {"type": "register", "room": room, "participant": participant}
        self.sock.sendto(json.dumps(message).encode("utf-8"), self.server_addr)
        payload, _ = self.sock.recvfrom(4096)
        reply = json.loads(payload.decode("utf-8"))
        if reply.get("type") != "ack":
            raise RuntimeError("registration failed")

    def bye(self, room: str, participant: str) -> None:
        message = {"type": "bye", "room": room, "participant": participant}
        try:
            self.sock.sendto(json.dumps(message).encode("utf-8"), self.server_addr)
        except OSError:
            pass


class AudioSender:
    def __init__(self, server_host: str, server_port: int, sample_rate: int = 8000, frame_duration_ms: int = 20):
        self.control = UDPControlClient(server_host, server_port)
        self.codec = MuLawCodec()
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.samples_per_frame = (sample_rate * frame_duration_ms) // 1000

    def close(self) -> None:
        self.control.close()

    def stream_pcm(self, room: str, participant: str, pcm: bytes) -> SenderMetrics:
        self.control.register(room, participant)
        metrics = SenderMetrics()
        sender_id = participant_id(participant)
        start_deadline = time.monotonic()
        timestamp = 0

        try:
            for sequence, frame in enumerate(frame_pcm(pcm, self.samples_per_frame), start=1):
                encoded = self.codec.encode(frame)
                flags = 0
                if self.codec.is_silence(frame):
                    metrics.silence_frames += 1
                    flags |= FLAG_SILENCE
                if sequence * self.samples_per_frame * 2 >= len(pcm):
                    flags |= FLAG_EOS

                packet = MediaPacket(
                    sequence=sequence,
                    timestamp=timestamp,
                    sender_id=sender_id,
                    send_time_ms=time.time_ns() // 1_000_000,
                    frame_samples=self.samples_per_frame,
                    payload=encoded,
                    flags=flags,
                )
                raw = packet.to_bytes()
                self.control.sock.sendto(raw, self.control.server_addr)
                metrics.frames_sent += 1
                metrics.bytes_sent += len(raw)
                timestamp += self.samples_per_frame

                target = start_deadline + sequence * (self.frame_duration_ms / 1000.0)
                remaining = target - time.monotonic()
                if remaining > 0:
                    time.sleep(remaining)
        finally:
            self.control.bye(room, participant)

        return metrics


class AudioReceiver:
    def __init__(
        self,
        server_host: str,
        server_port: int,
        sample_rate: int = 8000,
        frame_duration_ms: int = 20,
        initial_prefill_frames: int = 3,
    ):
        self.control = UDPControlClient(server_host, server_port)
        self.codec = MuLawCodec()
        self.sample_rate = sample_rate
        self.frame_duration_ms = frame_duration_ms
        self.buffer = AdaptiveJitterBuffer(frame_duration_ms=frame_duration_ms, initial_prefill_frames=initial_prefill_frames)
        self._stop = threading.Event()
        self._recv_thread: threading.Thread | None = None
        self._last_good_pcm: bytes | None = None

    def close(self) -> None:
        self._stop.set()
        if self._recv_thread:
            self._recv_thread.join(timeout=1.0)
        self.control.close()

    def receive_to_wav(
        self,
        room: str,
        participant: str,
        output_path: str | Path,
        startup_timeout_s: float = 2.0,
        tail_timeout_s: float = 2.0,
        ready_event: threading.Event | None = None,
    ) -> ReceiverMetrics:
        self.control.register(room, participant)
        self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._recv_thread.start()
        if ready_event is not None:
            ready_event.set()

        pcm_frames: list[bytes] = []
        started_wait = time.time()
        while not self.buffer.ready():
            if time.time() - started_wait > startup_timeout_s:
                raise TimeoutError(f"receiver {participant} did not receive enough packets")
            time.sleep(0.005)

        last_packet_at = time.time()
        while not self._stop.is_set():
            packet, concealed = self.buffer.pop()
            if packet is None and not concealed:
                time.sleep(self.frame_duration_ms / 1000.0)
                continue

            if packet is not None:
                pcm = self.codec.decode(packet.payload)
                self._last_good_pcm = pcm
                last_packet_at = time.time()
            else:
                pcm = self.codec.plc(self._last_good_pcm, self.sample_rate * self.frame_duration_ms // 1000)

            pcm_frames.append(pcm)

            if self.buffer.completed() and self.buffer.depth() == 0:
                break
            if time.time() - last_packet_at > tail_timeout_s and self.buffer.depth() == 0:
                break
            time.sleep(self.frame_duration_ms / 1000.0)

        output_path = str(output_path)
        write_wav_mono_pcm16(output_path, self.sample_rate, b"".join(pcm_frames))
        self.control.bye(room, participant)
        self._stop.set()
        if self._recv_thread:
            self._recv_thread.join(timeout=1.0)

        return ReceiverMetrics(
            frames_decoded=self.buffer.stats.played,
            frames_concealed=self.buffer.stats.concealed,
            jitter_ms=self.buffer.stats.jitter_ms,
            average_network_delay_ms=self.buffer.stats.average_network_delay_ms,
            underruns=self.buffer.stats.underruns,
            late_packets=self.buffer.stats.late,
            duplicates=self.buffer.stats.duplicates,
            output_path=output_path,
        )

    def _recv_loop(self) -> None:
        self.control.sock.settimeout(0.2)
        while not self._stop.is_set():
            try:
                payload, _ = self.control.sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            if payload.startswith(b"{"):
                continue
            try:
                packet = MediaPacket.from_bytes(payload)
            except Exception:
                continue
            arrival_ms = time.time_ns() // 1_000_000
            self.buffer.push(packet, arrival_ms)
