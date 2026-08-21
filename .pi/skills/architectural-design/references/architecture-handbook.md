# Standalone Architecture Handbook

This handbook is the self-contained distilled knowledge base for the skill. Apply it with the workflow in `SKILL.md`; do not treat patterns as default technology choices.

## 1. Architecture reasoning loop

```text
Outcome and scope
→ facts / assumptions / constraints
→ architecture drivers and measurable scenarios
→ domain ownership and invariants
→ options and consequences
→ selected structure and operating model
→ validation, rollout, and evolution
```

### Facts, assumptions, decisions

| Type | Meaning | Rule |
|---|---|---|
| Fact | Confirmed project/domain information | Cite user-provided or measured evidence when available. |
| Assumption | Needed but unconfirmed input | Mark it, state impact if false, assign validation. |
| Decision | A chosen constraint/structure | Give alternatives, consequences, owner, and review trigger. |

Do not conceal an assumption inside a diagram. Unknown peak rate, data classification, RTO/RPO, tenant model, or legal obligation can change the architecture.

## 2. Requirements and quality attributes

### Functional versus architecture-driving requirements

A functional requirement states **what** the system does. An architecture driver is a requirement or constraint whose failure substantially changes structure, data, runtime, or operations.

Typical drivers:

- user-visible latency or throughput at a known workload;
- data correctness, duplication, ordering, freshness, or auditability;
- outage/data-loss tolerance (RTO/RPO);
- security/privacy/tenant and regulatory boundary;
- independent release, ownership, or scaling;
- fixed deadline, budget, existing contract, or operational ability.

### Quality-scenario template

```text
ID / priority:
Source:
Stimulus:
Environment:
Affected artifact:
Required response:
Measure / acceptance threshold:
Validation:
```

Use both **runtime scenarios** and **change scenarios**.

- Runtime: “At 4× peak, accepted checkout requests achieve p99 < 400 ms; overload receives a bounded rejection rather than exhausting database connections.”
- Change: “A new tax rule is added in one bounded context without modifying payment or fulfilment modules, and is released within one sprint.”

A quality statement without a workload/failure context and a measure is a wish, not an acceptance criterion.

## 3. Modular structure and domain design

### Decomposition order

1. Identify actor goals, critical journeys, commands, business facts/events, rules/policies, and exceptional paths.
2. State business invariants: what must never become false, who is authorized to change it, and what transaction boundary can enforce it.
3. Group cohesive language and rules into bounded contexts/modules.
4. Give each context a data owner and contract; do not use shared tables as the integration API.
5. Map team ownership, external/legacy boundaries, and protocol direction.
6. Only then decide whether a context needs a separate deployment.

### Module boundary tests

A boundary is promising when it has most of these properties:

- a coherent ubiquitous language and responsibility;
- its own invariants and authoritative data;
- minimal synchronous knowledge of another module's internals;
- a clear contract and stable direction of dependency;
- a plausible owner/team and independently testable behavior;
- different release, scale, security, locality, or failure needs if it is to become a service.

### Coupling warning signs

- two services write the same tables or must deploy in lockstep;
- request chains traverse many services to answer a simple user action;
- events are imperative commands with hidden receiver assumptions;
- domain rules are duplicated in multiple services;
- a “shared library” carries business behavior and forces synchronized releases;
- a generic platform boundary is created before there are multiple proven consumers.

### Modular monolith baseline

For an uncertain or early domain, use a modular monolith: enforce module APIs, dependency direction, separate persistence ownership at least logically, contract tests, and independent module tests. This is a deliberate architecture, not “no architecture.” It retains a later extraction seam at lower operational cost.

## 4. APIs, contracts, and compatibility

### State-changing command contract

Specify:

- command intent and authoritative resource/invariant;
- authenticated actor and authorization rule at the protected resource;
- input validation and business preconditions;
- idempotency key, scope, retention period, and stored result;
- deadline/timeout behavior and unknown-outcome lookup;
- expected and retryable error classes;
- correlation/audit identifier;
- version and deprecation policy.

### Read/query contract

Specify source/read-model freshness, pagination/cursor stability, authorization filtering, cache/stale behavior, sorting/filter semantics, and partial/degraded behavior.

### Compatibility discipline

1. Prefer additive fields and tolerant readers.
2. Version semantics, not merely URL paths; a changed meaning can be breaking without a schema change.
3. Maintain consumer inventory and usage telemetry.
4. Announce a deprecation window, migration path, and removal owner/date.
5. Test producer/consumer compatibility and rollback paths before release.

## 5. Data, transactions, events, and reconciliation

### Ownership and source of truth

For every important entity define one authority. Replicas, search indexes, caches, reports, and analytical tables are derived views unless explicitly declared otherwise. They must have a freshness/rebuild/reconciliation story.

### Local transaction first

Keep an invariant local where possible. A local ACID transaction, database constraint, conditional write, or serialized state machine is usually safer than a distributed transaction.

### Cross-boundary state propagation

A robust default:

```text
local authoritative state change
+ atomically persisted outbox record
→ durable relay
→ at-least-once delivery
→ idempotent consumer
→ derived state or next workflow step
→ monitoring and reconciliation
```

The outbox solves atomic persistence of a local state change and notification intent. It does **not** by itself solve duplicate consumption, order, external side effects, schema evolution, or business reconciliation.

### Saga/workflow use

Use a saga or durable workflow for a long-running business process that spans owners. Model explicit states, timeouts, retry policy, compensation/forward recovery, human intervention, audit, and correlation. Compensation is a new business action, not an automatic undo: it can fail and may not restore the original world.

### Idempotency

Idempotency means repeated execution with the same operation identity has the intended single business effect. Define:

- operation identity/key and who creates it;
- deduplication storage and retention;
- concurrent duplicate behavior (wait, replay result, conflict);
- result persistence;
- downstream propagation/correlation;
- behavior after the retention window.

A timeout is not a failure proof. Design a status lookup or result replay route before allowing clients to retry.

### Ordering, replay, and deduplication

Do not require global order unless the business invariant needs it. Choose a partition/entity key for per-entity order. Consumers need deduplication and monotonic/version checks if duplicates or reordering are possible. Retain a replay source or a rebuild procedure for critical projections.

### Reconciliation

Eventual consistency is acceptable only with a repair story:

- compare authoritative and derived state at a defined cadence;
- identify mismatch ownership and severity;
- automatically repair where safe; create a manual/suspense queue otherwise;
- preserve audit evidence and track reconciliation lag/error rate.

### Schema/data migration

```text
expand schema/contract
→ deploy compatible readers/writers
→ dual-write or transform only if required
→ controlled backfill
→ verify and reconcile
→ switch reads/traffic
→ retire old path after observed stability
```

Throttle backfill, avoid locking hot paths, define rollback/forward repair, and never drop old data/schema before dependency inventory and measured cutover success.

## 6. Async processing and workflow safety

### Message contract checklist

- event vs command semantics and owner;
- schema/version/compatibility;
- payload classification and retention;
- producer authority and consumer expectations;
- delivery guarantee and duplicate behavior;
- ordering/partition key;
- retry, backoff, jitter, expiry, poison-message and DLQ policy;
- replay and observability/correlation;
- quota/backpressure and cost limits.

### Backpressure and overload

Queues defer load; they do not create capacity. Monitor arrival rate, completion rate, queue depth, queue age, retry rate and DLQ rate. Bound queues/concurrency, apply admission control, preserve critical work by priority, and provide a clear user outcome for rejected/deferred work.

## 7. Reliability and resilience

### Design hierarchy

```text
Prevent faults
→ absorb normal variation
→ isolate partial failure
→ degrade/shed load
→ recover
→ learn through drills and post-incident change
```

### Remote-call rules

- Set a deadline at the caller and propagate it; nested timeouts must fit the end-to-end budget.
- Retry only transient and safe/idempotent operations.
- Bound attempts and total retry time; use exponential backoff with jitter.
- Use retry budgets so a failing dependency cannot multiply load.
- Distinguish connection, read, server, and business errors; they do not share retry policy.
- A circuit breaker needs fallback/degradation semantics and recovery probes, not only an error counter.

### Isolation

Use separate concurrency pools, connection pools, queues, quotas, rate limits, or deployments for expensive downstreams, tenants, priorities, and critical/noncritical workloads. Isolation has a cost: unused capacity and more tuning. Apply it where one workload can otherwise exhaust another's resource.

### Availability, RTO, and RPO

- Availability target describes permitted downtime; it does not choose topology.
- RTO: maximum restoration time after a named failure.
- RPO: maximum accepted data loss window after a named failure.
- Name the failure domain: process, node, availability zone, region, provider, operator, or data corruption.
- Replication is not backup; backup is not recovery. Restore and failover must be rehearsed.

### Deployment safety

Use immutable/reproducible artifacts, automated health checks, progressive delivery, feature flags for behavior decoupled from deployment, observability gates, explicit rollback, and database migration compatibility. A rollback that cannot undo a data change needs a forward-repair plan.

## 8. Performance, scale, and cost

### Workload model

At minimum record:

```text
active users / tenants
peak and average arrival rate by journey
burst factor and duration
read/write mix and payload distribution
service time, concurrency, fan-out
p50/p95/p99 latency targets
data growth, retention, and access pattern
regional distribution and dependency quotas
```

Use Little's Law as a sanity check: `concurrency ≈ arrival rate × time in system`. As utilization approaches saturation, queues and tail latency grow nonlinearly; average latency/QPS hides this.

### Common bottlenecks

Connection pools, serial locks, hot keys/partitions, index write amplification, cross-region hops, fan-out, unbounded queues, retry storms, cache miss storms, synchronous dependency chains, and tenant noisy neighbours.

### Cost model

Treat cost as a quality attribute. Include compute, managed-service baseline, storage/retention, network egress, replica/DR headroom, observability ingestion/retention, nonproduction environments, licensing, and operator/on-call effort.

Track allocation/ownership, budget, anomaly, unit cost (such as cost per order/active tenant), utilization, and the cost of a reliability target. Do not purchase multi-region redundancy without comparing it to the business loss it prevents.

## 9. Security, privacy, and supply chain

### Threat-model loop

```text
assets and data classification
→ actors and trust boundaries
→ data/control flows and entry points
→ threats and abuse cases
→ controls and residual risks
→ detection, test, owner, review date
```

Consider spoofing, tampering, repudiation, information disclosure, denial of service, privilege escalation, tenant crossover, misuse of administration/support access, and third-party/supply-chain compromise.

### Baseline controls

- Strong identity for users and workloads; short-lived credentials where practical.
- Least privilege, deny by default, separation of duties for high-risk actions.
- Authorization near protected data/action, not only at the edge.
- Input validation, output encoding, safe error handling, rate/abuse controls.
- Secrets manager and rotation; no secrets in source, logs, images, or static configuration.
- Encryption in transit and at rest; key ownership, access, rotation, and recovery defined.
- Structured redacted logs, audit trail for sensitive/admin actions, retention/deletion policy.
- Tenant isolation tested across API, database, cache, search, message, object storage, backup/export, and support tools.

### Software supply chain

Minimize trusted build/release systems; protect source branches and CI identities; review changes; inventory dependencies and build tools; pin/verify dependencies; isolate ephemeral builds; sign and verify artifacts/provenance; generate SBOM; scan and monitor deployed components; keep deployment configuration under reviewable version control.

Security automation assists but does not replace review, ownership, incident response, and correct configuration.

### AI/RAG/agent systems

Treat prompts and retrieved content as untrusted input. Enforce authorization **before** retrieval and tool execution. Separate model reasoning from policy enforcement. Use tool allowlists with narrow schemas/permissions, structured outputs validated by code, confirmation for consequential actions, output safety checks, redacted audit/telemetry, adversarial evaluation, model/prompt/version registry, cost and rate limits, and a kill switch.

## 10. Observability and operations

### Telemetry contract

- **Metrics:** rate, errors, duration, saturation, queue depth/age, dependency outcomes, business correctness/reconciliation.
- **Logs:** structured, correlated, redacted, retention-aware; audit records distinct from debug logs.
- **Traces:** propagate context through sync and async boundaries; annotate operation, dependency, outcome, and approved dimensions.
- **Profiles/diagnostics:** use under controlled conditions for resource/performance investigations.

Avoid unbounded metric labels and sensitive/high-cardinality identifiers. Instrumentation should be stable and centrally configurable where possible.

### SLO discipline

Define a user-visible SLI, target/window, error-budget policy, owner, alert condition, and runbook. Alert on conditions needing action; dashboards support diagnosis but are not alerts. Include dependency and business-correctness signals, not only host CPU/memory.

### Operational readiness review

Before production, confirm owners/on-call, dashboards, runbooks, alert tests, capacity limits, dependency inventory, restoration procedure, deployment/rollback procedure, access/audit controls, data lifecycle, and escalation path.

## 11. Architecture review and delivery

### Review questions

1. What business outcome and measurable drivers are being optimized?
2. Which facts are known and which assumptions are risky?
3. Who owns each business invariant and source of truth?
4. What can fail, duplicate, arrive late, be unauthorized, or become overloaded?
5. What alternatives were rejected and which consequence is consciously accepted?
6. How is the proposal observed, secured, restored, and operated?
7. What evidence would disprove it, and when is the decision revisited?

### Delivery sequence

```text
Foundation: boundaries, contracts, identity, telemetry, deployment path
→ Thin vertical slice: one critical journey end-to-end with realistic failure handling
→ Hardening: load, threat, recovery, migration, and compatibility validation
→ Scale/automation: progressive delivery, capacity/DR, operational automation
→ Evolution: deprecate old paths and repay deliberate debt
```

Each phase needs an exit criterion. A component being deployed is not an exit criterion; a measurable behavior, safety property, or operational capability is.
