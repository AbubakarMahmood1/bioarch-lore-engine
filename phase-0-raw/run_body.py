"""
Phase 0 — Run the whole body in one process using threads.

This is the quick-test harness. It creates a shared queue (the nervous system)
and runs both organs as threads. You can also run organ_a.py and organ_b.py
separately to feel the decoupling more directly.

Try this:
  python run_body.py

Then try killing the process mid-run (Ctrl+C) and observe shutdown behavior.
"""

import queue
import threading
import signal
import sys

from organ_a import organ_a
from organ_b import organ_b


def main():
    # The shared event bus — Phase 0's primitive nervous system
    event_bus = queue.Queue(maxsize=50)

    # Create organ threads (daemon=True so they die if main thread dies)
    thread_a = threading.Thread(target=organ_a, args=(event_bus,), name="Organ-A", daemon=True)
    thread_b = threading.Thread(target=organ_b, args=(event_bus,), name="Organ-B", daemon=True)

    def shutdown(sig, frame):
        print("\n[Body] Received shutdown signal. Injecting shutdown event...")
        event_bus.put('{"type": "shutdown", "source": "body"}')
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)

    print("[Body] Starting all organs...")
    thread_a.start()
    thread_b.start()

    # Wait for publisher to finish
    thread_a.join()
    # Give subscriber time to process remaining events
    thread_b.join(timeout=10)

    print("[Body] All organs stopped.")


if __name__ == "__main__":
    main()
