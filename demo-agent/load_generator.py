from __future__ import annotations

import os
import time

from app import run_request
from instrumentation import configure_tracing


def main() -> None:
    configure_tracing()
    failure_rate = float(os.getenv("FAILURE_RATE", "0.08"))
    rpm = max(1, int(os.getenv("REQUESTS_PER_MINUTE", "30")))
    delay = 60 / rpm
    while True:
        run_request(failure_rate)
        time.sleep(delay)


if __name__ == "__main__":
    main()
