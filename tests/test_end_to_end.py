from pathlib import Path

from audio_comm_test1.eval import run_scenario
from audio_comm_test1.relay import NetworkImpairment


def test_end_to_end_1v3_streaming(tmp_path: Path):
    summary = run_scenario(
        name="pytest_1v3",
        room_size=4,
        impairment=NetworkImpairment(loss_rate=0.03, duplicate_rate=0.01, min_delay_ms=5, max_delay_ms=20),
        output_root=tmp_path,
        duration_s=1.2,
    )

    assert summary.room_size == 4
    assert len(summary.receivers) == 3
    assert summary.average_snr_db > 8.0
    assert summary.average_concealment_ratio < 0.25
    assert summary.relay["media_forwarded"] > 0
