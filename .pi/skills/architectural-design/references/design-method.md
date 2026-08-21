# Architecture Design Method

> This is a standalone method reference. It does not require local source files or an external knowledge base.

## 1. Design input hierarchy

Do not collapse these classes of input:

| Class | Question it answers | Examples |
|---|---|---|
| Outcome | Why build/change it? | Reduce payout failure, shorten onboarding, enable a new market |
| Functional requirement | What must it do? | Submit an order, approve an invoice, export an audit report |
| Quality attribute | How well must it do it? | p99 latency, SLO, RPO, privacy, modification lead time |
| Constraint | What cannot be changed? | Existing ERP, data residency, deadline, team skill, approved cloud |
| Assumption | What is not yet known? | Peak QPS, retention, availability target, growth rate |

Architecture begins where a requirement creates a consequential choice among structure, interface, data, deployment, and operational policies.

## 2. Quality-attribute scenarios

Use a concrete scenario rather than vague adjectives:

```text
Source:       who/what triggers the event?
Stimulus:     what happens?
Environment:  normal, peak, release, partial failure, recovery?
Artifact:     which system or boundary responds?
Response:     what must the system do?
Measure:      latency/availability/loss/cost/time threshold?
```

Examples:

- **Availability:** During loss of one availability zone, checkout continues accepting accepted orders and preserves no more than 30 seconds of confirmed-order data loss; recovery completes within 30 minutes.
- **Modifiability:** A new discount rule is deployed without changing payment or fulfilment code and without more than one scheduled migration.
- **Security:** A tenant administrator cannot retrieve another tenant's document by changing an identifier; authorization is enforced at each service/data boundary and access is auditable.
- **Performance:** At 4× normal peak, 99% of accepted search requests finish under 250 ms; excess traffic is shed with a retry-after response rather than exhausting the database pool.

Prioritize the top 3–7 scenarios. Conflicting scenarios define the architecture's real work.

## 3. From drivers to structure

1. Identify the critical journeys, state changes, business invariants, and failure consequences.
2. Decide the authoritative owner of each invariant and data set.
3. Create logical boundaries around cohesive language/rules and independent evolution.
4. Select interaction styles per boundary: synchronous command/query for immediate outcome; durable events/workflows for decoupled, long-running, or retryable work.
5. Choose physical deployment boundaries only when a driver justifies them.
6. Define the operating model before claiming the solution is production-ready.

## 4. Modularity and service boundaries

Begin with a modular monolith when the following are true: one team owns the product, releases usually move together, scale/failure requirements are shared, and the domain is still being discovered. Keep modules internally isolated through interfaces and ownership rules so later extraction is possible.

A separately deployed service is justified by one or more durable drivers:

- independently changing/releasing ownership;
- materially different runtime, scaling, data residency, or reliability needs;
- fault isolation that is valuable enough to pay for network and operational complexity;
- a stable business/data boundary and a team that can operate it;
- external integration/security isolation.

Extraction creates costs: distributed calls, partial failure, contract/version management, duplicate observability/security work, data consistency, testing environments, operational ownership, and on-call load. Include them in the option table.

## 5. Architecture view checklist

| View | Must answer |
|---|---|
| Context | Who uses it? What external systems, ownership and trust boundaries exist? |
| Container | What runnable/data units exist, what responsibility does each own, and what protocols connect them? |
| Runtime | What occurs on happy path, timeout, duplicate request, dependency failure, and recovery? |
| Data | Which unit is authoritative? Classification, retention, replication, backup, lineage and migration? |
| Deployment | Which failure domains exist? How does traffic enter, scale, deploy, fail over and recover? |
| Operational | Which SLIs/SLOs, logs/metrics/traces, alert actions and runbooks demonstrate health? |

## 6. Evolution as a first-class design concern

For any architecture change, declare:

- compatibility policy and contract version strategy;
- expand → dual-read/dual-write if needed → backfill → verify/reconcile → cut over → contract/deprecate sequence;
- rollback point and irreversible operations;
- feature flag/graduated rollout policy;
- observability that proves the new and old paths agree;
- removal owner and deadline; temporary dual paths otherwise become permanent debt.
