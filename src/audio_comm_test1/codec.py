from __future__ import annotations

import audioop


class MuLawCodec:
    payload_type = 1

    def encode(self, pcm16: bytes) -> bytes:
        return audioop.lin2ulaw(pcm16, 2)

    def decode(self, payload: bytes) -> bytes:
        return audioop.ulaw2lin(payload, 2)

    def rms(self, pcm16: bytes) -> int:
        return audioop.rms(pcm16, 2)

    def is_silence(self, pcm16: bytes, threshold: int = 220) -> bool:
        return self.rms(pcm16) < threshold

    def plc(self, last_good_pcm16: bytes | None, frame_samples: int) -> bytes:
        if not last_good_pcm16:
            return b"\x00\x00" * frame_samples
        return audioop.mul(last_good_pcm16, 2, 0.82)
