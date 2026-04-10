# Body Architecture — Toy Project

> **The Vibe:** What if software was designed like a human body — modular, resilient,
> organ-transplantable, but still one coherent organism?
>
> **The Goal:** Not to ship a product. To *feel* distributed systems concepts in your
> hands by building a simulation where the architecture IS the point.
>
> **Philosophy:** Same as CDLC — separate what you're building from how you build it.
> Test ideas in the project. Keep the document as a living map, not a spec.

---

## What You Already Know (Context Check)

Before starting, recognize what you're already bringing in:

- **BLE mesh FYP** = you have already built a peer-to-peer event-passing system.
  Nodes discovered each other, passed messages, handled disconnects. That IS the
  nervous system pattern. You just didn't have the framing.
- **Docker, Golang, Python, Pub/Sub** = the entire Phase 1-3 stack is already in
  your hands. You're not learning tools from scratch — you're applying them to a
  new mental model.
- **Vibe workflow** = steal from open source, see how it evolves. That's the method here too.

---

## The Concept Map

Before touching code, this is the mental model you're building toward:

| Human Body | Software Equivalent | Concrete Tool/Pattern |
|---|---|---|
| Brain / Spinal cord | Orchestrator / Event bus | Redis Pub/Sub or Streams |
| Organs (heart, liver, etc.) | Independent services | Separate Python/Go processes or containers |
| Nervous system signals | Async messages / events | JSON events over pub/sub channels |
| Immune system | Circuit breaker / health checks | Circuit breaker pattern, Docker healthchecks |
| Enteric nervous system | Local autonomy / edge logic | Services that decide locally, report upward |
| Hormonal broadcast | Pub/Sub (slow, wide broadcast) | Redis channel patterns (wildcard subscribe) |
| Neural point-to-point signal | Direct API / gRPC | REST or gRPC between two specific services |
| Organ transplant | Swappable service | Same interface, different implementation |
| Death of a cell / graceful degradation | Service crash + restart | Docker restart policy, circuit breaker open state |

---

## The Project: Lore Engine (Biomimetic Edition)

A simulated fictional universe where **the architecture is the story**.

Three to five "organs" (independent processes/containers) represent factions or
characters. They communicate only through a shared event bus — they never call each
other directly. They can die and restart without taking the others down.

**The point is not the story. The point is watching the system behave like a body.**

---

## Phases

Each phase stands alone. Complete one before moving. Don't skip ahead because it
sounds more interesting — the later phases only make sense once you've felt the
earlier ones.

---

### Phase 0 — No Docker, No Tools. Just the Idea.

**Goal:** Get two processes talking through a shared channel. Feel what decoupling
actually means before adding any infrastructure.

**What to build:**
- Two Python scripts (or Go goroutines — your choice)
- One "organ" publishes events to a list/queue in memory or a shared file
- The other reads from it and reacts
- Neither imports the other. Neither knows the other's name.

**The test:** Kill one script mid-run. Does the other crash? If yes, they're still
coupled. Fix it until the answer is no.

**Output:** Two scripts, one shared channel primitive (even just a Python `queue.Queue`
passed between threads counts), no infrastructure.

**Resources:**
- Python `threading` + `queue.Queue`: standard library, zero setup
- Go channels + goroutines: also zero setup, built into the language
- Erlang/Elixir processes: if you want to feel the Actor Model in its purest form,
  even a 50-line Elixir script with two GenServer processes is illuminating

**You're done with Phase 0 when:** You can kill one process and the other keeps
running (or fails gracefully with a message, not a crash).

---

### Phase 1 — Swap the Channel for Redis

**Goal:** Replace your toy shared-memory channel with a real message broker.
Same logic, new nervous system.

**What to build:**
- Spin up Redis via Docker: `docker run -d -p 6379:6379 redis:7-alpine`
- Rewrite your two Phase 0 scripts to publish/subscribe over Redis Pub/Sub
- Add a third "organ" that subscribes to the same channel and does something
  different with the same event

**Why Redis and not Kafka/RabbitMQ:**
- Redis Pub/Sub = zero config, one Docker command, works with `redis-py` (Python)
  or `go-redis` (Go) in about 10 lines
- Kafka and RabbitMQ are the right choice later — for now they add infrastructure
  overhead before you've validated the concept
- The tradeoff to know: Redis Pub/Sub does **not** persist messages. If a subscriber
  is offline when a message fires, it misses it. That's a feature for learning
  (you can see graceful degradation in action), not a bug.

**Redis Streams** (upgrade from plain Pub/Sub) persist messages and support consumer
groups — closer to Kafka but still one Docker container. Use this if you want
subscribers to catch up on missed events.

**The test:** Start the publisher. Start subscribers one at a time. Watch who gets
what. Then kill a subscriber mid-stream and restart it. What did it miss?

**You're done with Phase 1 when:** Three independent processes are communicating
through Redis without importing each other or knowing the others exist.

---

### Phase 2 — Containerize the Body

**Goal:** Each organ becomes a container. The whole body starts with one command.

**What to build:**
- Write a `Dockerfile` for each service (keep them small — Python alpine or Go scratch)
- Write a `docker-compose.yml` that spins up Redis + all your services
- Add healthchecks to each service so Docker knows if it's alive
- Add `restart: unless-stopped` so crashed containers come back automatically

**Minimal `docker-compose.yml` skeleton:**
```yaml
version: "3.8"
services:
  redis:
    image: redis:7-alpine
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  organ-brain:
    build: ./brain
    environment:
      REDIS_HOST: redis
    depends_on:
      redis:
        condition: service_healthy
    restart: unless-stopped

  organ-heart:
    build: ./heart
    environment:
      REDIS_HOST: redis
    depends_on:
      redis:
        condition: service_healthy
    restart: unless-stopped
```

**The test:** `docker compose up`. Kill one container manually
(`docker kill <container>`). Watch it restart. Does the rest of the system notice?
Does it compensate or just carry on?

**You're done with Phase 2 when:** `docker compose up` brings your entire body to
life, and killing one container doesn't take the rest down.

---

### Phase 3 — Teach an Organ to Fail Gracefully

**Goal:** Implement the immune system — a circuit breaker. When a service is sick,
the system detects it, stops hammering it, waits, and tries again.

**What to build:**
- Add a circuit breaker to any service that calls an unreliable dependency
- The circuit has three states: Closed (normal), Open (failing, stop calling),
  Half-Open (testing recovery)
- Simulate failure: add a random crash or a sleep to one service, watch the
  circuit open and close

**Minimal Python circuit breaker (from scratch, ~40 lines):**
```python
from enum import Enum
from datetime import datetime, timedelta
from threading import Lock

class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"

class CircuitBreaker:
    def __init__(self, failure_threshold=3, recovery_timeout=10):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = timedelta(seconds=recovery_timeout)
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._last_failure_time = None
        self._lock = Lock()

    def call(self, fn, *args, **kwargs):
        with self._lock:
            if self._state == CircuitState.OPEN:
                if datetime.now() - self._last_failure_time >= self.recovery_timeout:
                    self._state = CircuitState.HALF_OPEN
                else:
                    raise Exception("Circuit open — service unavailable")
        try:
            result = fn(*args, **kwargs)
            with self._lock:
                self._failure_count = 0
                self._state = CircuitState.CLOSED
            return result
        except Exception:
            with self._lock:
                self._failure_count += 1
                self._last_failure_time = datetime.now()
                if self._failure_count >= self.failure_threshold:
                    self._state = CircuitState.OPEN
            raise
```

**Or use a library:** `pybreaker` (Python) or `github.com/sony/gobreaker` (Go) —
both are thin wrappers that do exactly this.

**The test:** Kill a dependency. Watch the circuit open. Wait. Watch it go half-open.
Bring the dependency back. Watch it close.

**You're done with Phase 3 when:** One organ can be completely down and the rest of
the system degrades gracefully instead of cascading into failure.

---

### Phase 4 — Local Autonomy (The Enteric Nervous System)

**Goal:** Give one organ the ability to make local decisions without waiting for
the central bus. Model the gut-brain — it acts first, reports later.

**What to build:**
- Pick one service (the "reflexive" organ)
- Give it a local in-memory cache or state it uses to make instant decisions
- It only publishes results to the bus *after* deciding locally
- Add a simple "sync" event it listens for to reconcile its local state with
  the rest of the system

**Why this matters:** This is exactly how edge computing works. This is also how
your BLE mesh worked — each node made local decisions and propagated results.
You're not learning a new concept, you're naming what you already did.

**The test:** Cut the Redis connection for one service. It should keep functioning
using local state. When Redis comes back, it reconciles.

**You're done with Phase 4 when:** One service can operate in "island mode" and
rejoin the system cleanly.

---

### Phase 5 — Observability (Blood Tests)

**Goal:** You can't debug what you can't see. Add internal telemetry — the body's
equivalent of a blood panel.

**What to build:**
- Add structured logging to every service (JSON logs, not print statements)
- Add a simple health endpoint to each service (HTTP GET `/health` returns status)
- Optional: plug in Prometheus + Grafana via Docker Compose for real metrics

**Minimal health endpoint (FastAPI, Python):**
```python
from fastapi import FastAPI
app = FastAPI()

@app.get("/health")
def health():
    return {"status": "alive", "circuit": circuit_breaker.state.value}
```

**The test:** While the system is running, hit `/health` on each service. Can you
tell which organs are stressed without reading code?

**You're done with Phase 5 when:** You can diagnose the system's state from the
outside without killing it.

---

### Phase 6 — Organ Transplant

**Goal:** Replace one service implementation completely without the rest of the
system noticing.

**What to build:**
- Pick one organ (e.g., the one that decides what happens when an event fires)
- Rewrite it in a different language or with different logic
- The event schema stays the same. The channel name stays the same.
- Deploy the new version alongside the old, then swap.

**This is the organ transplant.** The rest of the body doesn't care that the liver
is now Golang instead of Python, as long as it processes the same blood.

**You're done with Phase 6 when:** You have demonstrably swapped one organ's
implementation and the system continued running.

---

## Tool Reference

| Tool | Use | Install |
|---|---|---|
| Redis | Nervous system (event bus) | `docker run -d -p 6379:6379 redis:7-alpine` |
| `redis-py` | Python Redis client | `pip install redis` |
| `go-redis` | Go Redis client | `go get github.com/redis/go-redis/v9` |
| Docker Compose | Spin up the whole body | comes with Docker Desktop |
| `pybreaker` | Circuit breaker (Python) | `pip install pybreaker` |
| `gobreaker` | Circuit breaker (Go) | `go get github.com/sony/gobreaker` |
| FastAPI | Health endpoints (Python) | `pip install fastapi uvicorn` |
| Elixir/OTP | Actor model, pure form | `brew install elixir` or asdf |

---

## Concepts Glossary (The Names for Things You Already Know)

- **Actor Model** — processes that don't share memory, communicate only by passing
  messages. Erlang/Elixir's native model. Your BLE mesh nodes were actors.
- **Pub/Sub** — publish to a channel; anyone subscribed receives it. Hormonal
  broadcast pattern. Redis, Kafka, RabbitMQ all do this.
- **Circuit Breaker** — three-state pattern: Closed → Open → Half-Open.
  Stops hammering a failing service. Named after electrical circuits.
- **Graceful Degradation** — the system keeps running at reduced capability when
  a component fails, rather than crashing entirely.
- **Event-Driven Architecture** — services react to events rather than calling
  each other directly. Decoupled by design.
- **Autonomic Computing** — systems that self-configure, self-heal, self-optimize.
  IBM coined it. Your OS throttling CPU on battery is autonomic.
- **Enteric Nervous System** — the "second brain" in your gut. Makes local decisions
  without involving the main brain. Maps to edge computing / local autonomy.
- **Conway's Law** — your software architecture will mirror your team structure.
  Why microservices exist: organizational, not just technical.
- **Erlang OTP** — Open Telecom Platform. The supervisor/worker model that makes
  Erlang processes self-healing. "Let it crash" philosophy.
- **Chaos Engineering** — deliberately killing parts of a live system to test
  resilience. Netflix's Chaos Monkey. White blood cells as adversarial testers.

---

## Reading / Watching (When Curiosity Hits, Not Before)

Don't front-load. Come back to these when a phase raises a question.

- [Elixir Getting Started](https://elixir-lang.org/getting-started/introduction.html) —
  official docs, excellent quality, free
- [Elixir in Action (book)](https://www.manning.com/books/elixir-in-action-third-edition) —
  widely considered the best OTP deep-dive
- [Redis Pub/Sub docs](https://redis.io/docs/manual/pubsub/) — concise, covers
  everything for Phase 1
- [Circuit Breaker pattern](https://martinfowler.com/bliki/CircuitBreaker.html) —
  Martin Fowler's original write-up, short
- [The Actor Model paper](https://en.wikipedia.org/wiki/Actor_model) — Wikipedia
  is fine for orientation

---

## Experiment Log

Use this section the same way you use `_EXPERIMENT_*.md` in your writing projects.
When you try something and it works or fails, note it here. Don't let ideas die
undocumented.

| Idea | Phase | Status | Notes |
|---|---|---|---|
| | | | |

---

## Status

| Phase | Status | Notes |
|---|---|---|
| 0 — Two scripts, one channel | Not started | |
| 1 — Redis as nervous system | Not started | |
| 2 — Containerize | Not started | |
| 3 — Circuit breaker | Not started | |
| 4 — Local autonomy | Not started | |
| 5 — Observability | Not started | |
| 6 — Organ transplant | Not started | |

---

*This document is a map, not a contract. Update it as the project evolves.
If a phase reveals something unexpected, add it here before moving on.*
