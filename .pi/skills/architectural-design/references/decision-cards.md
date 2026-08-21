# Architecture Decision Cards

Use a card as a decision aid, not a substitute for scenario analysis. A recommendation only applies when its stated conditions and validation evidence are true.

## Card 1 — Modular monolith or independently deployed services?

| Item | Guidance |
|---|---|
| Trigger | A module needs different release cadence, scale, reliability isolation, compliance boundary, or autonomous ownership. |
| Default | Modular monolith: explicit module interfaces, no cross-module table writes, independent tests, and a documented extraction seam. |
| Split when | The domain boundary and owner are stable **and** at least one durable driver makes independent deployment valuable. |
| Avoid split when | One small team, coupled releases, volatile domain language, no operational ownership, or split only for “future scale”. |
| Costs accepted by split | Remote failure, distributed data, contract versioning, test environments, telemetry/security duplication, on-call and platform cost. |
| Validate | Trace release/dependency coupling; load/failure-isolation test; team on-call capacity review; extraction prototype only for the disputed boundary. |
| Basis | Module boundaries, release/dependency coupling, team ownership, and failure-isolation measurements. |

## Card 2 — Synchronous call or durable asynchronous workflow?

| Item | Guidance |
|---|---|
| Trigger | A cross-context operation has latency, availability, or long-running coordination needs. |
| Prefer sync | Caller needs an immediate authoritative result; work is short; dependency is necessary and bounded; failure can be exposed directly. |
| Prefer async/workflow | Work can complete later; a durable command/event boundary exists; retries/compensation/independent scaling matter; external/human steps occur. |
| Mandatory async controls | Correlation ID, idempotent consumer, ordering key if required, retry/backoff, DLQ, expiry, replay, audit, and reconciliation. |
| Do not claim | “Async gives exactly once.” Normally delivery is at least once and effects require idempotency. |
| Validate | Simulate duplicate, late, reordered and poison messages; measure queue age/backlog/recovery. |
| Basis | Message durability, ordering, replay, idempotency, and recovery requirements established for the system. |

## Card 3 — Strong or eventual consistency?

| Item | Guidance |
|---|---|
| Start with | State the invariant, the authoritative owner, who can observe stale state, maximum stale window, and cost of divergence. |
| Prefer local strong transaction | One owner can enforce the invariant in one transactional store; incorrect state is unacceptable (for example ledger balance or inventory allocation). |
| Prefer eventual consistency | A projection/secondary view is acceptable after delay; the source of truth remains clear; rebuild/reconcile is possible. |
| Cross-boundary approach | Local transaction + outbox, then idempotent consumers/projections; saga/workflow for business compensation; reconciliation for residual divergence. |
| Never omit | User-visible pending state, duplicate handling, timeout-unknown outcome, repair ownership, and monitoring. |
| Validate | Kill relay/consumer, replay events, compare projection with source, and perform reconciliation at target scale. |
| Basis | Business invariant, stale-read tolerance, authoritative owner, and reconciliation evidence. |

## Card 4 — Cache or direct source-of-truth read?

| Item | Guidance |
|---|---|
| Use cache for | Read amplification, predictable hot data, latency reduction, or source protection — only after defining staleness and failure behaviour. |
| Define | Key ownership, TTL/invalidation, fill strategy, negative caching, stampede prevention, capacity/eviction, tenant/data sensitivity, and bypass path. |
| Prefer source read | A read requires authoritative/transactional data, cache invalidation would violate an invariant, or traffic does not justify the added operational risk. |
| Failure modes | Stale data, hot key, cache stampede, eviction storm, unavailable cache, dual-write inconsistency. |
| Validate | Cold-cache load test, invalidation correctness test, hot-key test, cache outage/degradation drill. |
| Basis | Measured source pressure, latency budget, freshness tolerance, and cache failure drill. |

## Card 5 — Design a safe state-changing API

| Item | Guidance |
|---|---|
| Required | Explicit command semantics, authorization at resource boundary, idempotency key/scope, input validation, deadline, response/error model, audit/correlation ID. |
| Timeout rule | Timeout yields an unknown result; client may retry only using the same idempotency key and a documented status lookup/result replay path. |
| Versioning | Prefer additive changes, tolerant readers, consumer inventory, telemetry for old versions, and timed deprecation. |
| Async handoff | Persist command/result and outbox atomically when later processing is needed. |
| Validate | Duplicate request, concurrent request, lost response, replay, unauthorized tenant/object access, and schema compatibility tests. |
| Basis | API contract, authorization test, idempotency/replay test, and audit/trace requirements. |

## Card 6 — Availability target and disaster-recovery topology

| Item | Guidance |
|---|---|
| Start with | Business loss per outage/data loss, dependency SLOs, RTO, RPO, legal/data-residency limits, and operational ability to run the topology. |
| Single region / multi-AZ | Default for most workloads; protect against node/AZ failure with tested restore and failover. |
| Multi-region | Justify with regional outage, latency, residency, or continuity driver; define write authority, replication/conflict policy, failover and failback. |
| Avoid | “Active-active” without conflict semantics, traffic control, operational drills, and the cost/headcount to support it. |
| Validate | Restore test, AZ/region failure simulation, DNS/traffic failover, dependency degradation, measured RTO/RPO. |
| Basis | Business loss model, dependency SLOs, restore/failover drills, and measured RTO/RPO. |

## Card 7 — Multi-tenant isolation model

| Item | Guidance |
|---|---|
| Choose boundary | Shared table with tenant key, schema/database per tenant, account/project per tenant, or dedicated deployment — based on threat, compliance, noisy-neighbour, customization, and cost. |
| Always enforce | Tenant identity from authenticated context, authorization at each protected resource, query/storage partition guard, cache/message/search index isolation, audit and deletion/retention policy. |
| Do not trust | Client-supplied tenant ID as authorization evidence. |
| Validate | Cross-tenant ID substitution, bulk export/search/cache/message access, backup/restore isolation, quota exhaustion/noisy-neighbour test. |
| Basis | Threat model, tenant-isolation tests, compliance needs, and noisy-neighbour/load evidence. |

## Card 8 — AI/RAG/Agent architecture boundary

| Item | Guidance |
|---|---|
| Treat as | A security-sensitive integration system, not merely a prompt plus a model. |
| Separate | User identity/entitlement, retrieved-data filtering, model invocation, tool permissions, output validation, approval workflow, evaluation, and audit. |
| Guard against | Prompt injection (direct/indirect), data exfiltration, tool escalation, poisoned retrieval data, unsafe output/action, model/version drift and runaway cost. |
| Require | Per-tool least privilege, explicit confirmation for consequential actions, structured outputs validated by code, redacted telemetry, offline/online evaluation and kill switch. |
| Validate | Adversarial prompts and retrieved documents, authorization bypass attempts, tool-call simulation, leakage tests, quality regression and cost-limit tests. |
| Basis | Tool/data permission model, adversarial evaluation, leakage testing, quality evaluation, and cost limits. |
