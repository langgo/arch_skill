# Domain and System Design Reference

> This is a standalone reference for design reasoning. Confirm domain-specific rules with the user rather than assuming them from prior material.

## Domain modelling and bounded contexts

- Model the language people use in the workflow: commands, events, policies, aggregates/entities, value objects, read models, and exceptions.
- A **bounded context** owns its vocabulary, business rules, and usually its data. Do not split it just because its tables differ.
- Make ownership visible: one authoritative writer for a business invariant. Other contexts integrate by contract, replicated read model, or event — not by direct writes to its database.
- Use an anti-corruption layer at legacy/vendor boundaries so external data structures and semantics do not become internal domain concepts.
- A synchronous API is a contract, not a database proxy. A domain event is a fact that has occurred, not an imperative remote command disguised as an event.

## State, transactions, events, and workflows

| Need | Preferred technique | Required safeguards |
|---|---|---|
| One local invariant | Local ACID transaction | constraints, idempotency where externally invoked |
| Publish state change reliably | Transactional outbox + relay | durable outbox, at-least-once consumers, replay/dedup |
| Multi-context business process | Saga/workflow | explicit states, timeout, compensations, audit, reconciliation |
| Long-running human/external task | Durable workflow/state machine | correlation ID, deadline, retries, manual intervention |
| Derived/query data | Async projection/read model | freshness target, backfill/rebuild, source-of-truth link |

Exactly-once is usually a scoped claim (for example, exactly once in one database transaction), not an end-to-end property. Explain the scope.

## APIs and integration

- Commands cause a requested state transition; queries return data and must not cause material side effects.
- For mutating external requests: require idempotency key/scope, define conflict/retry response, and preserve a result for safe retry.
- Version deliberately: additive changes first; tolerate unknown fields; deprecate with consumer inventory, telemetry, dates, and migration support.
- For asynchronous channels define schema/version, partition/ordering key, retention, producer ownership, consumer contract, retry/DLQ policy, replay procedure, and data classification.
- Timeouts are contractual. A timeout means the caller does not know the outcome; do not blindly retry a non-idempotent operation.

## Data architecture

1. Name the system of record and data owner per entity/invariant.
2. Choose storage based on access pattern, consistency/durability, growth, query needs, operational skill, and recovery, not popularity.
3. Specify indexing/partition key and hot-key risks; a partition strategy is part of the data design.
4. Define lifecycle: classification, encryption, access policy, retention, deletion, archive, backup restore test, and audit.
5. Define migration: expand schema, compatibility, backfill rate limit, reconciliation, cutover metrics, and rollback/forward repair.

## Reliability and overload

Design in layers: prevent → absorb → isolate → shed/degrade → recover → learn.

- Set deadline/timeouts at every remote boundary; propagate cancellation/deadline where supported.
- Retry only transient, safe/idempotent operations; bound attempts and total time; use exponential backoff plus jitter and a retry budget.
- Isolate pools/queues/concurrency limits by downstream/tenant/workload; a shared unbounded pool spreads failure.
- Circuit breaking and load shedding must have user-visible fallback/response semantics and recovery probes.
- Rate limit at a boundary appropriate to the resource being protected; decide identity/key, quota, burst, fairness, and client behaviour.
- Define RTO/RPO against concrete failure domains, then test restore/failover. Replication is not automatically backup, and backup is not automatically recovery.

## Security, privacy, and supply chain

Threat model early:

1. Assets/data classification and regulatory obligations.
2. Actors, trust boundaries, data flows, entry points, and privileged operations.
3. Threats/abuse cases: spoofing, tampering, repudiation, information disclosure, denial of service, elevation of privilege, tenant crossover, AI prompt/tool/data abuse where relevant.
4. Controls, residual risk, detection, owner, and verification.

Minimum architecture controls:

- strongly authenticated workload/user identity; short-lived credentials; secrets manager rather than source/config files;
- authorization close to the protected resource; deny by default; least privilege; tenant identity propagated and enforced rather than trusted from a client field;
- encryption in transit and at rest; key ownership/rotation; avoid logging sensitive values;
- dependency/SBOM, protected build/release provenance, signing/attestation policy, patch/vulnerability ownership;
- retention/deletion/audit requirements designed into data models and integrations.

For AI systems add: model/tool/data access boundaries, prompt-injection and indirect-content threat paths, output validation, human approval for consequential actions, data leakage evaluation, model/version registry, evaluation and monitoring.

## Observability and operations

Define telemetry around user outcomes and architectural boundaries:

- **Metrics:** request, error, duration, saturation, queue depth/age, business correctness/reconciliation, dependency health.
- **Logs:** structured, correlated, redacted, retention-aware, with event/audit semantics separated from debug logs.
- **Traces:** context propagation through synchronous and asynchronous paths; spans identify dependency, operation, outcome, and tenant only when policy permits.
- **SLO:** user-visible indicator, target, window, error budget, alert condition, owner, and action.

An alert is actionable only when a human/automation has a known response. Link critical alerts to a runbook and a dashboard that enables diagnosis.

## Capacity and FinOps

Start with a load model: arrival rate by journey, burst factor, payload, read/write ratio, service time, concurrency, data growth, retention, regional distribution, and dependency quotas.

- Validate the bottleneck with representative traffic, not average QPS alone; queueing drives tail latency near saturation.
- Include connection pools, downstream quotas, cache hit rate, partition/hot-key distribution, storage IOPS, bandwidth/egress, and recovery headroom.
- Define cost allocation tags/tenancy, budgets and anomaly alerts, unit economics (for example cost/order), commitment utilization, and scale-down policy.
- Model the cost of redundancy, observability, data retention, egress, non-production environments, and on-call/operational labour — not just compute.
