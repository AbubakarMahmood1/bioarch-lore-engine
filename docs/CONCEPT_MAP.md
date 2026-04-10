# Concept Map — Body ↔ Software

Quick reference for the biological ↔ software mappings.
Pull this up when you forget which pattern maps to which body part.

---

## Organs → Services

| Human Body | Software Equivalent | Concrete Tool/Pattern |
|---|---|---|
| Brain / Spinal cord | Orchestrator / Event bus | Redis Pub/Sub or Streams |
| Organs (heart, liver) | Independent services | Separate Python/Go processes or containers |
| Nervous system signals | Async messages / events | JSON events over pub/sub channels |
| Immune system | Circuit breaker / health checks | Circuit breaker pattern, Docker healthchecks |
| Enteric nervous system | Local autonomy / edge logic | Services that decide locally, report upward |
| Hormonal broadcast | Pub/Sub (slow, wide broadcast) | Redis channel patterns (wildcard subscribe) |
| Neural point-to-point | Direct API / gRPC | REST or gRPC between two specific services |
| Organ transplant | Swappable service | Same interface, different implementation |
| Cell death | Service crash + restart | Docker restart policy, circuit breaker |

---

## Communication Patterns

| Pattern | Biology | Software | When to Use |
|---|---|---|---|
| Nervous (fast, direct) | Nerve impulse | REST / gRPC call | One service needs an answer now |
| Hormonal (slow, broadcast) | Hormone in bloodstream | Pub/Sub event | Everyone who cares should react |
| Reflex (local, no brain) | Spinal reflex arc | Local cache / edge logic | Can't wait for central authority |
| Immune (detect + respond) | White blood cells | Circuit breaker + health checks | Protect healthy organs from sick ones |

---

## Key Terms

- **Actor Model** — Processes that don't share memory, communicate only by passing messages.
- **Pub/Sub** — Publish to a channel; anyone subscribed receives it.
- **Circuit Breaker** — Closed → Open → Half-Open. Stops hammering a failing service.
- **Graceful Degradation** — System keeps running at reduced capability when a component fails.
- **Event-Driven Architecture** — Services react to events rather than calling each other directly.
- **Autonomic Computing** — Systems that self-configure, self-heal, self-optimize.
- **Conway's Law** — Software architecture mirrors team communication structure.
- **Chaos Engineering** — Deliberately killing parts of a live system to test resilience.
