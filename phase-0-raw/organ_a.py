"""
Phase 0 — Organ A (Publisher)
Two scripts, one shared channel. No infrastructure.

Run this alongside organ_b.py. They communicate through a shared queue
without importing each other. Kill one — the other should survive.
"""

import queue
import threading
import time
import json
import random


def organ_a(event_bus: queue.Queue):
    """
    The first organ. Publishes events to a shared queue.
    Think of this as a heartbeat generator — it fires events at intervals.
    """
    events = [
        {"type": "heartbeat", "bpm": 72},
        {"type": "alert", "message": "anomaly detected in sector 4"},
        {"type": "heartbeat", "bpm": 80},
        {"type": "faction_move", "faction": "wanderer", "action": "entered_territory"},
        {"type": "heartbeat", "bpm": 65},
    ]

    print("[Organ A] Starting — publishing events to the bus...")

    for event in events:
        event["timestamp"] = time.time()
        event["source"] = "organ_a"

        try:
            event_bus.put(json.dumps(event), timeout=2)
            print(f"[Organ A] Published: {event['type']}")
        except queue.Full:
            print("[Organ A] Bus is full — skipping event (backpressure)")

        time.sleep(random.uniform(0.5, 1.5))

    # Signal that we're done
    event_bus.put(json.dumps({"type": "shutdown", "source": "organ_a"}))
    print("[Organ A] Done publishing.")


if __name__ == "__main__":
    # Shared event bus — the "nervous system" for Phase 0
    shared_bus = queue.Queue(maxsize=50)

    # In Phase 0, you run this file and organ_b.py separately.
    # For a quick test, uncomment below to run both in threads:
    #
    # from organ_b import organ_b
    # t_a = threading.Thread(target=organ_a, args=(shared_bus,), daemon=True)
    # t_b = threading.Thread(target=organ_b, args=(shared_bus,), daemon=True)
    # t_a.start()
    # t_b.start()
    # t_a.join()
    # t_b.join()

    # Standalone: just publish to the bus (pair with organ_b.py reading from it)
    organ_a(shared_bus)
