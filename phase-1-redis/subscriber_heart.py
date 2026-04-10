"""
Phase 1 — Subscriber: Heart Organ
Listens to lore.events and reacts to heartbeat events specifically.
Ignores events it doesn't care about — single responsibility.

Run:
  python subscriber_heart.py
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
            print(f"[Heart] Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
            return client
        except redis.ConnectionError:
            print(f"[Heart] Redis not ready, retrying... ({attempt + 1}/10)")
            import time; time.sleep(2)
    raise ConnectionError("Could not connect to Redis")


def listen():
    client = connect_redis()
    pubsub = client.pubsub()
    pubsub.subscribe(CHANNEL)

    print(f"[Heart] Subscribed to {CHANNEL}. Listening...")

    def shutdown(sig, frame):
        print("\n[Heart] Shutting down gracefully...")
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
            print("[Heart] Malformed event — skipping")
            continue

        event_type = event.get("type")

        if event_type == "shutdown":
            print("[Heart] Received shutdown. Exiting.")
            break

        elif event_type == "heartbeat":
            bpm = event.get("bpm", "?")
            if isinstance(bpm, (int, float)) and bpm > 100:
                print(f"[Heart] WARNING — Elevated heartbeat: {bpm} bpm")
            else:
                print(f"[Heart] Normal heartbeat: {bpm} bpm")

        # Ignore all other event types — not our responsibility


if __name__ == "__main__":
    listen()
