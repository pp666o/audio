from __future__ import annotations

import heapq
import json
import random
import socket
import threading
import time
from dataclasses import dataclass

from .packet import MediaPacket


@dataclass(frozen=True)
class NetworkImpairment:
    loss_rate: float = 0.0
    duplicate_rate: float = 0.0
    min_delay_ms: int = 0
    max_delay_ms: int = 0
    corrupt_rate: float = 0.0


@dataclass
class RelayMetrics:
    registered_clients: int = 0
    media_received: int = 0
    media_forwarded: int = 0
    media_dropped: int = 0
    media_duplicated: int = 0
    media_corrupted: int = 0


class UDPRelayServer:
    def __init__(self, host: str, port: int, impairment: NetworkImpairment | None = None, seed: int = 7):
        self.host = host
        self.port = port
        self.impairment = impairment or NetworkImpairment()
        self.metrics = RelayMetrics()
        self._rng = random.Random(seed)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self._sock.settimeout(0.2)
        self._stop = threading.Event()
        self._recv_thread: threading.Thread | None = None
        self._dispatch_thread: threading.Thread | None = None
        self._clients: dict[tuple[str, int], dict[str, str]] = {}
        self._rooms: dict[str, set[tuple[str, int]]] = {}
        self._send_heap: list[tuple[float, tuple[str, int], bytes]] = []
        self._heap_lock = threading.Lock()

    def start(self) -> None:
        self._sock.bind((self.host, self.port))
        self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
        self._dispatch_thread = threading.Thread(target=self._dispatch_loop, daemon=True)
        self._recv_thread.start()
        self._dispatch_thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._recv_thread:
            self._recv_thread.join(timeout=1.0)
        if self._dispatch_thread:
            self._dispatch_thread.join(timeout=1.0)
        self._sock.close()

    def bound_port(self) -> int:
        return self._sock.getsockname()[1]

    def snapshot_metrics(self) -> dict[str, int]:
        return {
            "registered_clients": self.metrics.registered_clients,
            "media_received": self.metrics.media_received,
            "media_forwarded": self.metrics.media_forwarded,
            "media_dropped": self.metrics.media_dropped,
            "media_duplicated": self.metrics.media_duplicated,
            "media_corrupted": self.metrics.media_corrupted,
        }

    def _recv_loop(self) -> None:
        while not self._stop.is_set():
            try:
                payload, addr = self._sock.recvfrom(65535)
            except socket.timeout:
                continue
            except OSError:
                break
            if payload.startswith(b"{"):
                self._handle_control(payload, addr)
            else:
                self._handle_media(payload, addr)

    def _dispatch_loop(self) -> None:
        while not self._stop.is_set():
            task = None
            with self._heap_lock:
                if self._send_heap and self._send_heap[0][0] <= time.time():
                    _, addr, payload = heapq.heappop(self._send_heap)
                    task = (addr, payload)
            if task is None:
                time.sleep(0.001)
                continue
            addr, payload = task
            try:
                self._sock.sendto(payload, addr)
            except OSError:
                continue

    def _handle_control(self, payload: bytes, addr: tuple[str, int]) -> None:
        try:
            message = json.loads(payload.decode("utf-8"))
        except Exception:
            return

        msg_type = message.get("type")
        if msg_type == "register":
            room = str(message["room"])
            participant = str(message["participant"])
            self._clients[addr] = {"room": room, "participant": participant}
            self._rooms.setdefault(room, set()).add(addr)
            self.metrics.registered_clients = len(self._clients)
            self._sock.sendto(json.dumps({"type": "ack", "room": room, "participant": participant}).encode("utf-8"), addr)
        elif msg_type == "bye":
            self._remove_client(addr)

    def _handle_media(self, payload: bytes, addr: tuple[str, int]) -> None:
        client = self._clients.get(addr)
        if not client:
            return
        try:
            MediaPacket.from_bytes(payload)
        except Exception:
            return

        room = client["room"]
        self.metrics.media_received += 1
        peers = self._rooms.get(room, set())
        for peer_addr in peers:
            if peer_addr == addr:
                continue
            self._forward_with_impairment(payload, peer_addr)

    def _forward_with_impairment(self, payload: bytes, peer_addr: tuple[str, int]) -> None:
        if self._rng.random() < self.impairment.loss_rate:
            self.metrics.media_dropped += 1
            return

        outgoing = payload
        if self.impairment.corrupt_rate > 0 and self._rng.random() < self.impairment.corrupt_rate and len(outgoing) > 32:
            mutated = bytearray(outgoing)
            offset = self._rng.randint(28, len(mutated) - 1)
            mutated[offset] ^= 0x0F
            outgoing = bytes(mutated)
            self.metrics.media_corrupted += 1

        copies = 2 if self._rng.random() < self.impairment.duplicate_rate else 1
        if copies == 2:
            self.metrics.media_duplicated += 1

        for copy_index in range(copies):
            delay_ms = self._rng.randint(self.impairment.min_delay_ms, self.impairment.max_delay_ms)
            if copy_index == 1:
                delay_ms += self._rng.randint(1, 4)
            send_at = time.time() + (delay_ms / 1000.0)
            with self._heap_lock:
                heapq.heappush(self._send_heap, (send_at, peer_addr, outgoing))
            self.metrics.media_forwarded += 1

    def _remove_client(self, addr: tuple[str, int]) -> None:
        client = self._clients.pop(addr, None)
        if not client:
            return
        room = client["room"]
        peers = self._rooms.get(room)
        if peers is not None:
            peers.discard(addr)
            if not peers:
                self._rooms.pop(room, None)
        self.metrics.registered_clients = len(self._clients)
