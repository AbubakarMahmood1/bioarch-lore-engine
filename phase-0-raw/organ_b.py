"""
Phase 0 — Organ B (Subscriber / Reactor)
Reads from the shared queue and reacts. Doesn't know who published the event.

The goal: if Organ A dies, this should keep running (or exit gracefully).
It should never crash because the publisher went away.
"""

import queue
import json
import time


def organ_b(event_bus: queue.Queue):
    """
    The second organ. Listens to the shared queue and reacts.
    Think of this as a liver — it processes whatever flows through.
    """
    print("[Organ B] Starting — listening for events on the bus...")

    while True:
        try:
            raw = event_bus.get(timeout=5)
            event = json.loads(raw)

            event_type = event.get("type", "unknown")

            if event_type == "shutdown":
                print(f"[Organ B] Received shutdown from {event.get('source')}. Exiting gracefully.")
                break

            elif event_type == "heartbeat":
                bpm = event.get("bpm", "?")
                status = "normal" if 60 <= bpm <= 100 else "WARNING"
                print(f"[Organ B] Heartbeat received: {bpm} bpm — {status}")

            elif event_type == "alert":
                print(f"[Organ B] ALERT: {event.get('message', 'no details')}")

            elif event_type == "faction_move":
                print(f"[Organ B] Faction '{event.get('faction')}' action: {event.get('action')}")

            else:
                print(f"[Organ B] Unknown event type: {event_type} — ignoring")

        except queue.Empty:
            print("[Organ B] No events for 5s — bus is quiet. Still alive.")
            continue

        except json.JSONDecodeError:
            print("[Organ B] Malformed event — skipping")
            continue

    print("[Organ B] Shut down cleanly.")


if __name__ == "__main__":
    # Standalone mode: create a bus and wait for events
    # In real Phase 0, you'd use the threaded runner in organ_a.py
    shared_bus = queue.Queue(maxsize=50)
    organ_b(shared_bus)
