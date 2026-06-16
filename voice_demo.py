from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from audio_comm_test1.audio import generate_demo_pcm, read_wav_mono_pcm16
from audio_comm_test1.client import AudioReceiver, AudioSender
from audio_comm_test1.eval import run_scenario
from audio_comm_test1.relay import NetworkImpairment, UDPRelayServer


def main() -> None:
    parser = argparse.ArgumentParser(description="Standalone UDP audio communication demo")
    subparsers = parser.add_subparsers(dest="command", required=True)

    server_parser = subparsers.add_parser("server")
    server_parser.add_argument("--host", default="127.0.0.1")
    server_parser.add_argument("--port", type=int, default=19000)
    server_parser.add_argument("--loss-rate", type=float, default=0.0)
    server_parser.add_argument("--duplicate-rate", type=float, default=0.0)
    server_parser.add_argument("--min-delay-ms", type=int, default=0)
    server_parser.add_argument("--max-delay-ms", type=int, default=0)

    sender_parser = subparsers.add_parser("send")
    sender_parser.add_argument("--host", default="127.0.0.1")
    sender_parser.add_argument("--port", type=int, default=19000)
    sender_parser.add_argument("--room", required=True)
    sender_parser.add_argument("--participant", default="alice")
    sender_parser.add_argument("--wav", default="")
    sender_parser.add_argument("--duration", type=float, default=3.2)

    receiver_parser = subparsers.add_parser("receive")
    receiver_parser.add_argument("--host", default="127.0.0.1")
    receiver_parser.add_argument("--port", type=int, default=19000)
    receiver_parser.add_argument("--room", required=True)
    receiver_parser.add_argument("--participant", required=True)
    receiver_parser.add_argument("--output", required=True)

    simulate_parser = subparsers.add_parser("simulate")
    simulate_parser.add_argument("--room-size", type=int, default=2)
    simulate_parser.add_argument("--loss-rate", type=float, default=0.0)
    simulate_parser.add_argument("--duplicate-rate", type=float, default=0.0)
    simulate_parser.add_argument("--min-delay-ms", type=int, default=0)
    simulate_parser.add_argument("--max-delay-ms", type=int, default=0)
    simulate_parser.add_argument("--output-dir", default=str(PROJECT_ROOT / "outputs" / "adhoc"))

    args = parser.parse_args()

    if args.command == "server":
        server = UDPRelayServer(
            args.host,
            args.port,
            impairment=NetworkImpairment(
                loss_rate=args.loss_rate,
                duplicate_rate=args.duplicate_rate,
                min_delay_ms=args.min_delay_ms,
                max_delay_ms=args.max_delay_ms,
            ),
        )
        server.start()
        print(f"relay listening on {args.host}:{server.bound_port()}")
        try:
            while True:
                time.sleep(1.0)
                print(json.dumps(server.snapshot_metrics(), ensure_ascii=False))
        except KeyboardInterrupt:
            pass
        finally:
            server.stop()
        return

    if args.command == "send":
        sender = AudioSender(args.host, args.port)
        try:
            if args.wav:
                _, pcm = read_wav_mono_pcm16(args.wav)
            else:
                pcm = generate_demo_pcm(duration_s=args.duration)
            result = sender.stream_pcm(args.room, args.participant, pcm)
            print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        finally:
            sender.close()
        return

    if args.command == "receive":
        receiver = AudioReceiver(args.host, args.port)
        try:
            result = receiver.receive_to_wav(args.room, args.participant, args.output)
            print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))
        finally:
            receiver.close()
        return

    if args.command == "simulate":
        summary = run_scenario(
            name="adhoc",
            room_size=args.room_size,
            impairment=NetworkImpairment(
                loss_rate=args.loss_rate,
                duplicate_rate=args.duplicate_rate,
                min_delay_ms=args.min_delay_ms,
                max_delay_ms=args.max_delay_ms,
            ),
            output_root=args.output_dir,
        )
        print(json.dumps(summary.__dict__, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
