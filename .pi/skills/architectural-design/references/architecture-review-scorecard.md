# Architecture Review Scorecard

Use this after drafting a design, before approving a consequential change, or during an existing-system review. It is a decision aid, not a substitute for accountable human approval.

## How to score

Score each applicable dimension from **0 to 4**:

| Score | Meaning | Approval implication |
|---:|---|---|
| 0 | Missing, contradictory, or creates an unbounded critical risk | Block approval until corrected or explicitly accepted by accountable owner |
| 1 | Recognized but vague; design depends on unvalidated assumptions | Conditional approval only with a dated remediation/validation plan |
| 2 | Coherent baseline design, but significant gaps or weak evidence remain | Proceed only for a limited/guarded phase; track P1 remediation |
| 3 | Specific, testable, owned, and operationally credible | Meets normal production-design bar |
| 4 | Strong evidence from realistic validation; clear evolution and recovery behavior | Reusable reference-quality design |

Do not use an average to hide a critical defect. Any applicable **P0 gate** scored 0 blocks production approval. Any applicable P0 gate scored 1 requires an explicitly accepted time-bounded exception and a rollout guardrail.

## Severity and release gates

| Severity | Definition | Required action |
|---|---|---|
| P0 | Could cause material security breach, irreversible data/financial loss, unsafe action, regulatory violation, or uncontrolled outage | Fix before production; exception requires accountable executive/risk owner, time limit, rollback/containment plan |
| P1 | Could cause serious operational cost, correctness degradation, difficult recovery, or significant delivery delay | Plan/owner/date before broad rollout; may proceed only with bounded blast radius |
| P2 | Quality, maintainability, or efficiency concern without near-term critical impact | Add to roadmap/technical debt register |

### Default production gates

These must be explicitly addressed whenever applicable:

1. Business invariant and authoritative data owner.
2. State-changing API idempotency and timeout-unknown outcome.
3. Identity, authorization, tenant/data isolation, and secrets.
4. Backup/restore or recovery method with stated RTO/RPO for critical data.
5. Rollout, rollback or forward-repair path.
6. User-impact SLI/SLO, actionable alert, and operational owner.
7. Capacity/admission control for predictable peak or overload.
8. Data migration/backfill/reconciliation where data or contracts change.

## Scorecard

### A. Business, scope, and ownership

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Business outcome, success metric, critical journeys, and out-of-scope items are explicit |  |  |
| Facts, assumptions, constraints, and decision horizon are separated |  |  |
| Accountable owner/team exists for each module, data authority, and operational service |  |  |
| Core domain, supporting domain, generic capability, and external/legacy boundary are clear |  |  |
| Critical business invariants and legal/contractual obligations are stated |  |  |

**P0 gate:** no owner or no definition of a financial/safety/compliance-critical invariant.

### B. Quality attributes and trade-offs

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Top quality attributes are prioritized, not merely listed |  |  |
| Runtime quality scenarios contain workload/failure context and measurable acceptance criteria |  |  |
| Change/modifiability scenarios cover expected business evolution |  |  |
| At least baseline plus one credible alternative were compared for consequential decisions |  |  |
| Chosen trade-offs, rejected options, and review triggers are recorded in ADRs or equivalent |  |  |

**P1 warning:** “high availability”, “secure”, “scalable”, or “fast” has no target, workload, or validation.

### C. Boundaries, contracts, and evolution

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Module/service boundary follows business language, invariant, ownership, or durable runtime need |  |  |
| Dependency direction and data ownership prevent hidden shared-database coupling |  |  |
| Sync/async contract semantics, timeouts, errors, versions, and compatibility are defined |  |  |
| State-changing API has authentication, authorization, validation, idempotency, and result/status semantics |  |  |
| Contract/schema deprecation has consumer inventory, compatibility path, owner, and end date |  |  |

**P0 gate:** an externally reachable state-changing operation can duplicate an irreversible business effect after retry/timeout.

### D. Data correctness and consistency

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Each critical entity has an authoritative source and an owner |  |  |
| Transaction boundary/enforcement mechanism protects every stated invariant |  |  |
| Derived data/cache/index freshness, rebuild, and user-visible stale behavior are defined |  |  |
| Async publication/consumption has delivery assumption, deduplication, ordering, retry/DLQ, replay, and correlation |  |  |
| Cross-boundary workflow has timeout, compensation/forward repair, manual handling, and reconciliation |  |  |
| Migration/backfill has expand/cutover/verification/rollback-or-forward-repair plan |  |  |

**P0 gate:** no reconciliation/recovery path where eventual consistency can affect money, rights, inventory, or compliance records.

### E. Reliability, recovery, and overload

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Failure domains and critical dependencies are identified |  |  |
| Remote calls have deadlines, bounded safe retries, retry budget, and degradation behavior |  |  |
| Resource isolation protects critical traffic from tenant/dependency/noncritical exhaustion |  |  |
| Admission control, quotas, rate limits, backpressure, and load shedding have user semantics |  |  |
| Backup, restore, failover, RTO, RPO, and recovery ownership are stated and tested/planed |  |  |
| Deployment uses health checks, progressive rollout, rollback/forward repair, and feature flags where warranted |  |  |

**P0 gate:** critical-data restore or failure recovery is assumed but unowned/untested.

### F. Security, privacy, and supply chain

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Assets/data classification, actors, trust boundaries, and abuse cases are mapped |  |  |
| Authentication, authorization, least privilege, and admin/support access are designed at resource boundaries |  |  |
| Tenant isolation is enforced and tested in APIs, storage, cache, search, messaging, export, and support tooling |  |  |
| Secrets, encryption, key lifecycle, redaction, audit, retention, and deletion are addressed |  |  |
| Supply-chain controls include review/protected changes, dependency inventory, build isolation, artifact integrity, and vulnerability response |  |  |
| AI systems, if present, address retrieval authorization, prompt injection, tool permissions, confirmation, output validation, and evaluation |  |  |

**P0 gate:** untrusted actor/content can access data or execute a consequential action beyond its authorization boundary.

### G. Operations and observability

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| User/business SLIs and SLOs are defined with owner and review window |  |  |
| Metrics, logs, and traces connect critical sync/async journeys without exposing sensitive data |  |  |
| Alerts are actionable, routed to an owner, and linked to runbooks |  |  |
| Dashboards expose latency, errors, saturation, queue age, dependency health, and business correctness as relevant |  |  |
| On-call, incident escalation, audit, maintenance, and operational access are feasible for the owning team |  |  |

**P1 warning:** dashboard-only observability with no alert condition or recovery action.

### H. Capacity, performance, and cost

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Workload model specifies peak/burst, read/write mix, payload, concurrency, data growth, geography, and dependency limits |  |  |
| Bottleneck hypothesis and load/benchmark plan target p95/p99 and saturation, not just average QPS |  |  |
| Connection, queue, partition/hot-key, storage, and downstream quota limits are bounded and monitored |  |  |
| Cost model includes baseline, scale, retention, egress, resilience headroom, telemetry, nonproduction, and operator cost |  |  |
| Cost ownership, budget/anomaly signal, unit metric, and scale-down policy are defined |  |  |

**P1 warning:** capacity is stated as instance count without workload, headroom, or failure behavior.

### I. Delivery and evolution

| Check | Score | Evidence / gap / remediation |
|---|---:|---|
| Plan has a thin vertical slice that validates the highest-risk journey early |  |  |
| Phases have measurable exit criteria and named owners |  |  |
| Rollout has blast-radius controls, progressive gates, and rollback/forward-repair decision points |  |  |
| Deliberate technical debt, temporary dual paths, and cleanup/removal dates are owned |  |  |
| Major assumptions have a test/prototype/review with threshold and decision consequence |  |  |

## Review output template

```text
Decision: Approved / Conditionally approved / Not approved
Scope reviewed:
Overall maturity: early / guarded production / production-ready / reference-quality

P0 blockers:
- [owner] [deadline] [required evidence]

P1 conditions before broad rollout:
- ...

Accepted trade-offs and expiry/review triggers:
- ...

Validation plan:
- hypothesis → test → pass/fail threshold → owner → date
```
