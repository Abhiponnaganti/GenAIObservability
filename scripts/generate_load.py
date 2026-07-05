#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the local demo agent for a fixed number of synthetic requests.")
    parser.add_argument("--requests", type=int, default=25)
    parser.add_argument("--failure-rate", type=float, default=0.08)
    args = parser.parse_args()

    demo_agent_dir = Path(__file__).resolve().parents[1] / "demo-agent"
    sys.path.insert(0, str(demo_agent_dir))

    from app import run_request
    from instrumentation import configure_tracing

    configure_tracing()
    for _ in range(args.requests):
        run_request(args.failure_rate)


if __name__ == "__main__":
    main()
