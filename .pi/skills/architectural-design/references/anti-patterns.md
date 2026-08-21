# Architecture Anti-Patterns and Remediation Cards

Use these cards during design and review. A pattern is not wrong because it is fashionable; it is dangerous when its assumptions are false or its obligations are omitted.

## 1. Premature microservices

**Symptoms**

- Small team, one release cadence, unstable domain language, but many deployables exist.
- Every feature touches several services and environments.
- “Scalability” is the only stated reason for splitting.

**Failure modes**

Distributed transactions, remote-call latency/failure, duplicated platform work, difficult local testing, operational overload, and slower delivery than a modular monolith.

**Remediation**

Restore/introduce module boundaries, move shared business behavior behind internal APIs, establish data ownership, measure independent scaling/release needs, and extract one stable bounded context only where a durable driver exists.

**Verify**

Deployment coupling, lead time, dependency graph, incident blast radius, and ownership/on-call capacity improve after the change.

## 2. Shared database disguised as microservices

**Symptoms**

Multiple services write the same tables, join across each other's schemas, or use the database as the integration mechanism.

**Failure modes**

Hidden coupling, impossible independent schema evolution, bypassed business rules, unclear authority, coordinated releases, data corruption.

**Remediation**

Declare the owner for each data set; expose behavior/contract rather than tables; create derived read models/events where needed; use an anti-corruption layer during migration; retire direct writes on a dated plan.

**Verify**

No unauthorized writes, schema migration can proceed independently, and consumer behavior works via supported contract only.

## 3. Dual write without atomicity or reconciliation

**Symptoms**

Application writes database + event/message/cache/search index in one request with no outbox, durable workflow, or repair job.

**Failure modes**

State committed but event missing, event delivered but state rolled back, duplicate/out-of-order update, silent divergent views.

**Remediation**

Use local transaction plus outbox for authoritative change/publication; idempotent consumers; correlation/versioning; retry/DLQ/replay; reconciliation between authority and derived stores.

**Verify**

Inject crashes at every write boundary, replay messages, and prove automatic/manual mismatch repair.

## 4. “Exactly once” as an unscoped promise

**Symptoms**

Design claims exactly-once processing across HTTP, queue, database, and external provider without defining the atomic boundary.

**Failure modes**

Duplicate money movement, duplicate notification, hidden non-idempotent external side effect, impossible recovery argument.

**Remediation**

State the actual delivery guarantee (usually at least once); define operation identity, idempotent effect/result store, dedup retention, order/version handling, and reconciliation. Scope any exactly-once guarantee to the mechanism that truly provides it.

**Verify**

Duplicate, timeout, retry, replay, crash-after-effect, and late-message tests.

## 5. Cache treated as the source of truth

**Symptoms**

Critical correctness depends on cache state; cache invalidation is vague; writes update cache and database independently.

**Failure modes**

Stale/incorrect authorization or balance, cache outage causing origin collapse, stampede, split-brain values, unverifiable recovery.

**Remediation**

Declare authoritative store; define read/write/invalidation/freshness semantics; coalesce misses; protect origin; make cache failure/degradation explicit; use transaction/outbox or versioned invalidation where required.

**Verify**

Cold cache, mass invalidation, hot key, cache unavailable, and stale-value correctness drills.

## 6. Unbounded retries, queues, and resource pools

**Symptoms**

Retries have no total budget, queues have no age/capacity/expiry control, or all workloads share one thread/connection pool.

**Failure modes**

Retry storm, queue never drains, latency collapse, memory exhaustion, noisy-neighbour outage, hidden data loss after retention expiry.

**Remediation**

Bound attempts/time and add jitter; separate retry budget; admission control; quotas/priorities; DLQ/expiry; queue-age monitoring; bulkheads per downstream/tenant/priority; compute drain rate.

**Verify**

Dependency outage and recovery under peak traffic; prove queue drain time and critical-path survival.

## 7. Backup mistaken for recoverability

**Symptoms**

Backup exists, but no restoration test, no measured RTO/RPO, no owner/runbook, or restore depends on missing credentials/infrastructure.

**Failure modes**

Data cannot be restored in time, corrupt/incomplete backup discovered during incident, recovery order unknown, unacceptable data loss.

**Remediation**

Name failure scenarios; set RTO/RPO; automate and rehearse restore; verify integrity and application readiness; define dependency order, access, communication, and failback.

**Verify**

Timed restore/failover drill with representative data and independent observer.

## 8. Availability target without failure-domain design

**Symptoms**

“99.99%” appears without dependency SLOs, maintenance policy, capacity after AZ/region loss, or failover procedure.

**Failure modes**

Redundancy does not survive the actual outage; maintenance consumes error budget; cross-region writes conflict; costly topology provides no measured benefit.

**Remediation**

Map failure domains; calculate surviving capacity; define RTO/RPO, write authority, replication/conflict behavior, traffic failover/failback, and drills. Align topology to business loss.

**Verify**

AZ/region/dependency failure exercise and capacity test in degraded topology.

## 9. Observability as logs only

**Symptoms**

Unstructured logs are the sole diagnostic tool; no user SLO, correlation, queue age, dependency view, alert action, or sensitive-data policy.

**Failure modes**

Slow incident detection, impossible distributed diagnosis, alert fatigue, sensitive-data leakage, no evidence of business correctness.

**Remediation**

Define SLIs/SLOs; structured redacted logs; trace/context propagation; metrics for rate/error/duration/saturation/queue age; dashboards; action-based alerts/runbooks; reconciliation metrics.

**Verify**

Tabletop incident: on-call identifies a simulated failure and follows a tested runbook within target time.

## 10. Tenant ID passed but not enforced

**Symptoms**

Client supplies `tenant_id`; authorization happens only at gateway; database/cache/search/message/export/support paths do not independently enforce isolation.

**Failure modes**

Cross-tenant data access, cache or index leaks, backup/export leakage, support-tool privilege escalation, noisy neighbours.

**Remediation**

Derive tenant context from authenticated identity; enforce at protected resource; include tenant in partition/cache/index/message boundaries; test exports/backups/admin access; add quota and audit.

**Verify**

Attempt cross-tenant identifier substitution and bulk operations across every storage/integration path.

## 11. Data migration without compatibility and repair plan

**Symptoms**

Destructive schema migration, immediate read cutover, large unthrottled backfill, no consumer inventory, or rollback assumes old data remains intact.

**Failure modes**

Outage/locks, partial backfill, incompatible old binary, duplicate/missing data, irrecoverable corruption, prolonged dual-write debt.

**Remediation**

Expand first; deploy compatible code; controlled backfill; compare/reconcile; progressive cutover; forward repair or rollback point; removal owner/date.

**Verify**

Rehearse against production-like volume/permissions; stop mid-backfill; roll forward/back; prove data correctness and latency headroom.

## 12. Agent or model output directly controls privileged tools

**Symptoms**

LLM output becomes SQL, deployment, payment, email, or external action without authorization, schema validation, confirmation, or audit.

**Failure modes**

Prompt injection, indirect retrieval attack, data leakage, privilege escalation, destructive action, unbounded cost.

**Remediation**

Treat model/retrieved content as untrusted; policy-check user and tool permissions outside model; narrow tool schemas; validate structured output; confirmation/human approval for consequential actions; logs/evals/kill switch.

**Verify**

Adversarial prompt/retrieval corpus, unauthorized tool request, malformed output, cross-tenant data request, cost/runaway simulation.

## 13. Big-bang architecture rewrite

**Symptoms**

Replacement system must reach feature parity before any value, has no incremental integration, and cannot validate major assumptions in production.

**Failure modes**

Long feedback cycle, hidden requirements, delayed value, migration cliff, duplicated effort, irreversible cutover failure.

**Remediation**

Use strangler/parallel-run where possible; choose a thin vertical slice; isolate capabilities; route progressively; reconcile outputs; retain rollback/forward-repair; retire old path deliberately.

**Verify**

One production-like journey runs end-to-end with measurable safety/cost/performance improvements before broad migration.

## 14. Technology choice substitutes for a design

**Symptoms**

Proposal says “use Kubernetes/Kafka/Redis/microservices/AI” but lacks business invariant, workload, ownership, failure handling, operations, or cost model.

**Failure modes**

Expensive complexity, no accountable behavior during failure, vendor/product lock-in, architecture cargo cult.

**Remediation**

Return to drivers and quality scenarios; compare baseline/options; name mechanism-level obligations; prototype disputed property; record ADR and review trigger.

**Verify**

A reviewer can explain, for each major component: purpose, owner, contract, failure behavior, SLO, cost driver, and removal/evolution path.
