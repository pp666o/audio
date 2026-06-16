from audio_comm_test1.audio import generate_demo_pcm, pcm_snr_db
from audio_comm_test1.codec import MuLawCodec


def test_mulaw_roundtrip_quality_is_reasonable():
    codec = MuLawCodec()
    pcm = generate_demo_pcm(duration_s=1.0)
    decoded = codec.decode(codec.encode(pcm))
    assert pcm_snr_db(pcm, decoded) > 25.0
