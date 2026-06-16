from audio_comm_test1.jitter import AdaptiveJitterBuffer
from audio_comm_test1.packet import MediaPacket


def test_jitter_buffer_conceals_missing_packet():
    buffer = AdaptiveJitterBuffer(frame_duration_ms=20, initial_prefill_frames=2, max_prefill_frames=2, start_sequence=10)

    first = MediaPacket(sequence=10, timestamp=0, sender_id=1, send_time_ms=1000, frame_samples=160, payload=b"A" * 160)
    third = MediaPacket(sequence=12, timestamp=320, sender_id=1, send_time_ms=1040, frame_samples=160, payload=b"B" * 160)

    buffer.push(first, 1010)
    buffer.push(third, 1060)

    assert buffer.ready()
    packet, concealed = buffer.pop()
    assert packet is not None and not concealed

    packet, concealed = buffer.pop()
    assert packet is None and concealed
    assert buffer.stats.concealed == 1
