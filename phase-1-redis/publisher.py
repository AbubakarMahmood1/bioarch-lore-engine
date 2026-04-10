"""
Phase 1 — Publisher (Redis Pub/Sub)
Publishes lore events to Redis channels. Subscribers don't need to exist yet.

Prerequisites:
  docker run -d -p 6379:6379 redis:7-alpine
  pip install redis

Run:
  python publisher.py
"""

import redis
import json
import time
import random
import os

REDIS_HOST = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))
CHANNEL = "lore.events"


def connect_redis():
    """Connect with retry logic — Redis might not be ready yet."""
    for attempt in range(10):
        try:
            client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            client.ping()
            print(f"[Publisher] Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")
            return client
        except redis.ConnectionError:
            print(f"[Publisher] Redis not ready, retrying... ({attempt + 1}/10)")
            time.sleep(2)
    raise ConnectionError("Could not connect to Redis")


def publish_events():
    client = connect_redis()

    events = [
        {"type": "faction_move", "faction": "wanderer", "action": "entered_dark_sector"},
        {"type": "heartbeat", "organ": "brain", "bpm": 72},
        {"type": "invasion_started", "location": "sector_4", "aggressor": "cosmic_entity"},
        {"type": "faction_move", "faction": "hero", "action": "rescued_civilian"},
        {"type": "heartbeat", "organ": "brain", "bpm": 110},
        {"type": "alert", "message": "cosmic entity dispatched assassin", "severity": "critical"},
    ]

    print(f"[Publisher] Publishing to channel: {CHANNEL}")

    for event in events:
        event["timestamp"] = time.time()
        event["source"] = "publisher"
        message = json.dumps(event)

        subscriber_count = client.publish(CHANNEL, message)
        print(f"[Publisher] {event['type']} -> {subscriber_count} subscriber(s)")

        time.sleep(random.uniform(1.0, 2.5))

    # Final shutdown signal
    client.publish(CHANNEL, json.dumps({"type": "shutdown", "source": "publisher"}))
    print("[Publisher] Done. Shutdown signal sent.")


if __name__ == "__main__":
    publish_events()
