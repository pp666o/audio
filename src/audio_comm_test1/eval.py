from __future__ import annotations

import json
import math
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path

from .audio import generate_demo_pcm, pcm_snr_db, read_wav_mono_pcm16, write_wav_mono_pcm16
from .client import AudioReceiver, AudioSender, ReceiverMetrics, SenderMetrics
from .relay import NetworkImpairment, UDPRelayServer


@dataclass
class ScenarioSummary:
    name: str
    room_size: int
    impairment: dict[str, float | int]
    sender: dict[str, int]
    receivers: list[dict[str, float | int | str]]
    average_snr_db: float
    average_concealment_ratio: float
    relay: dict[str, int]


def run_scenario(
    name: str,
    room_size: int,
    impairment: NetworkImpairment,
    output_root: str | Path,
    duration_s: float = 3.2,
    sample_rate: int = 8000,
) -> ScenarioSummary:
    output_dir = Path(output_root) / name
    output_dir.mkdir(parents=True, exist_ok=True)

    reference_pcm = generate_demo_pcm(sample_rate=sample_rate, duration_s=duration_s)
    reference_path = output_dir / "reference.wav"
    write_wav_mono_pcm16(reference_path, sample_rate, reference_pcm)

    relay = UDPRelayServer(host="127.0.0.1", port=0, impairment=impairment)
    relay.start()
    port = relay.bound_port()

    room = f"room-{name}"
    receiver_names = ["bob", "carol", "dave"][: max(1, room_size - 1)]
    receiver_results: list[tuple[str, ReceiverMetrics]] = []
    receiver_errors: list[tuple[str, str]] = []
    receiver_prefill_frames = max(3, min(6, 3 + math.ceil(impairment.max_delay_ms / 20.0)))
    receiver_ready_events = {participant: threading.Event() for participant in receiver_names}

    def receiver_job(participant: str) -> None:
        receiver = AudioReceiver(
            "127.0.0.1",
            port,
            sample_rate=sample_rate,
            initial_prefill_frames=receiver_prefill_frames,
        )
        try:
            result = receiver.receive_to_wav(
                room,
                participant,
                output_dir / f"{participant}.wav",
                ready_event=receiver_ready_events[participant],
            )
            receiver_results.append((participant, result))
        except Exception as exc:
            receiver_errors.append((participant, str(exc)))
        finally:
            receiver.close()

    receiver_threads = [threading.Thread(target=receiver_job, args=(participant,), daemon=True) for participant in receiver_names]
    for thread in receiver_threads:
        thread.start()

    for participant, event in receiver_ready_events.items():
        if not event.wait(timeout=2.0):
            raise TimeoutError(f"receiver {participant} did not become ready")

    sender = AudioSender("127.0.0.1", port, sample_rate=sample_rate)
    try:
        sender_result: SenderMetrics = sender.stream_pcm(room, "alice", reference_pcm)
    finally:
        sender.close()

    for thread in receiver_threads:
        thread.join(timeout=8.0)

    relay.stop()
    if receiver_errors:
        raise RuntimeError(f"receiver failures: {receiver_errors}")

    receiver_summaries: list[dict[str, float | int | str]] = []
    snrs: list[float] = []
    concealment_ratios: list[float] = []
    for participant, result in sorted(receiver_results, key=lambda item: item[0]):
        _, got_pcm = read_wav_mono_pcm16(result.output_path)
        snr = pcm_snr_db(reference_pcm, got_pcm)
        played_total = max(1, result.frames_decoded + result.frames_concealed)
        concealment_ratio = result.frames_concealed / played_total
        snrs.append(snr)
        concealment_ratios.append(concealment_ratio)
        receiver_summaries.append(
            {
                "participant": participant,
                "frames_decoded": result.frames_decoded,
                "frames_concealed": result.frames_concealed,
                "concealment_ratio": round(concealment_ratio, 4),
                "jitter_ms": round(result.jitter_ms, 3),
                "average_network_delay_ms": round(result.average_network_delay_ms, 3),
                "underruns": result.underruns,
                "late_packets": result.late_packets,
                "duplicates": result.duplicates,
                "snr_db": round(snr, 3),
                "output_path": result.output_path,
            }
        )

    return ScenarioSummary(
        name=name,
        room_size=room_size,
        impairment=asdict(impairment),
        sender=asdict(sender_result),
        receivers=receiver_summaries,
        average_snr_db=round(sum(snrs) / max(1, len(snrs)), 3),
        average_concealment_ratio=round(sum(concealment_ratios) / max(1, len(concealment_ratios)), 4),
        relay=relay.snapshot_metrics(),
    )


def run_full_evaluation(output_root: str | Path) -> dict[str, object]:
    output_dir = Path(output_root)
    output_dir.mkdir(parents=True, exist_ok=True)

    scenarios = [
        ("clean_1v1", 2, NetworkImpairment()),
        ("lossy_1v1", 2, NetworkImpairment(loss_rate=0.05, duplicate_rate=0.02, min_delay_ms=8, max_delay_ms=35)),
        ("lossy_1v3", 4, NetworkImpairment(loss_rate=0.08, duplicate_rate=0.03, min_delay_ms=10, max_delay_ms=45)),
    ]

    summaries = [run_scenario(name, room_size, impairment, output_dir) for name, room_size, impairment in scenarios]
    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "sample_rate": 8000,
        "frame_duration_ms": 20,
        "codec": "G.711 mu-law compatible companding via stdlib audioop",
        "scenarios": [asdict(item) for item in summaries],
    }
    (output_dir / "eval_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
