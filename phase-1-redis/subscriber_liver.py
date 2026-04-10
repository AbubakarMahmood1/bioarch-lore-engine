"""
Phase 1 — Subscriber: Liver Organ
Listens to lore.events and processes faction_move and alert events.
Filters toxins (threats) from the event stream.

Run:
  python subscriber_liver.py
"""

import redis
import json
import os
import signal
import sys

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
CHANNEL = "lore.events"


def connect_redis():
    for attempt in range(10):
        try:
            client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            client.ping()
            print(f"[Liver] Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
            return client
        except redis.ConnectionError:
            print(f"[Liver] Redis not ready, retrying... ({attempt + 1}/10)")
            import time; time.sleep(2)
    raise ConnectionError("Could not connect to Redis")


def listen():
    client = connect_redis()
    pubsub = client.pubsub()
    pubsub.subscribe(CHANNEL)

    print(f"[Liver] Subscribed to {CHANNEL}. Filtering threats...")

    threat_log = []

    def shutdown(sig, frame):
        print(f"\n[Liver] Shutting down. Processed {len(threat_log)} threats.")
        pubsub.unsubscribe()
        pubsub.close()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)

    for message in pubsub.listen():
        if message["type"] != "message":
            continue

        try:
            event = json.loads(message["data"])
        except json.JSONDecodeError:
            continue

        event_type = event.get("type")

        if event_type == "shutdown":
            print(f"[Liver] Shutdown received. Total threats filtered: {len(threat_log)}")
            break

        elif event_type == "alert":
            severity = event.get("severity", "unknown")
            msg = event.get("message", "no details")
            threat_log.append(event)
            print(f"[Liver] THREAT DETECTED [{severity}]: {msg}")

        elif event_type == "faction_move":
            faction = event.get("faction", "unknown")
            action = event.get("action", "unknown")
            print(f"[Liver] Faction activity: {faction} -> {action}")

        # Ignore heartbeats — that's the heart's job


if __name__ == "__main__":
    listen()
