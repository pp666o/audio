from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from audio_comm_test1.eval import run_full_evaluation


def main() -> None:
    output_dir = PROJECT_ROOT / "outputs"
    report = run_full_evaluation(output_dir)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
