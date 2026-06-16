from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass


MAGIC = b"AC"
VERSION = 1
HEADER = struct.Struct("!2sBBIIIQHH")

FLAG_SILENCE = 0x01
FLAG_EOS = 0x02


@dataclass(frozen=True)
class MediaPacket:
    sequence: int
    timestamp: int
    sender_id: int
    send_time_ms: int
    frame_samples: int
    payload: bytes
    payload_type: int = 1
    flags: int = 0

    def to_bytes(self) -> bytes:
        header = HEADER.pack(
            MAGIC,
            VERSION,
            self.flags,
            self.sequence,
            self.timestamp,
            self.sender_id,
            self.send_time_ms,
            self.frame_samples,
            len(self.payload),
        )
        return header + self.payload

    @classmethod
    def from_bytes(cls, data: bytes) -> "MediaPacket":
        if len(data) < HEADER.size:
            raise ValueError("packet too short")
        magic, version, flags, sequence, timestamp, sender_id, send_time_ms, frame_samples, payload_len = HEADER.unpack(
            data[: HEADER.size]
        )
        if magic != MAGIC:
            raise ValueError("invalid packet magic")
        if version != VERSION:
            raise ValueError(f"unsupported version: {version}")
        payload = data[HEADER.size : HEADER.size + payload_len]
        if len(payload) != payload_len:
            raise ValueError("truncated payload")
        return cls(
            sequence=sequence,
            timestamp=timestamp,
            sender_id=sender_id,
            send_time_ms=send_time_ms,
            frame_samples=frame_samples,
            payload=payload,
            flags=flags,
        )


def participant_id(name: str) -> int:
    return zlib.crc32(name.encode("utf-8")) & 0xFFFFFFFF
