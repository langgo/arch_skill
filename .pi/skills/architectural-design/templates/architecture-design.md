# <System / Decision Name>

## 1. Executive summary

- **Business outcome:**
- **Recommendation:**
- **Primary trade-off accepted:**
- **Decision owner / review date:**

## 2. Scope, assumptions, and open questions

### In scope

### Out of scope

### Assumptions to validate

| Assumption | Impact if false | Owner | Validation / deadline |
|---|---|---|---|
|  |  |  |  |

### Open questions

## 3. Architecture drivers

### Functional requirements

### Constraints

### Prioritized quality-attribute scenarios

| Priority | Scenario: source → stimulus → environment → artifact → response → measure | Evidence / owner |
|---:|---|---|
| P0 |  |  |

## 4. Domain, ownership, and context map

### Core/supporting/generic domains

### Bounded contexts and owned data

| Context/module | Responsibility and invariant | Authoritative data | Owner/team | Integration contracts |
|---|---|---|---|---|
|  |  |  |  |  |

### Critical state machines / business rules

## 5. Options and trade-offs

| Option | Driver fit | Delivery and operations cost | Key risks | Decision |
|---|---|---|---|---|
| Status quo/baseline |  |  |  |  |
| Option A |  |  |  |  |
| Option B |  |  |  |  |

## 6. Recommended architecture

### Context and container view

```mermaid
flowchart LR
    User[Actor] --> Edge[Entry/API]
    Edge --> App[Application / domain module]
    App --> Store[(System of record)]
```

### Runtime: critical write path

### Runtime: read, degraded, and recovery paths

### Deployment and failure domains

## 7. Data and integration

| Data/contract | Owner/source of truth | Access pattern / consistency | Lifecycle | Failure/reconciliation |
|---|---|---|---|---|
|  |  |  |  |  |

- API compatibility and idempotency:
- Events/workflows (ordering, retries, DLQ, replay):
- Migration/backfill/cutover/rollback:

## 8. Security, privacy, and compliance

### Assets, trust boundaries, and threats

| Asset/boundary | Threat or abuse case | Control | Detection/test | Residual risk |
|---|---|---|---|---|
|  |  |  |  |  |

- Identity and authorization:
- Tenant isolation:
- Encryption/secrets:
- Data classification, retention, deletion, audit:
- Supply-chain controls:

## 9. Reliability, observability, capacity, and cost

### Failure handling

- Timeouts/retry budget/idempotency:
- Isolation, circuit breaking, degradation, load shedding:
- Backup/restore, RTO/RPO, failover:

### Telemetry and operations

| SLI/SLO | Target | Alert condition | Owner/runbook |
|---|---|---|---|
|  |  |  |  |

### Capacity and cost model

| Variable | Assumption | Validation | Scaling/cost consequence |
|---|---|---|---|
| Peak requests |  |  |  |
| Data growth |  |  |  |
| Dependency quota |  |  |  |

## 10. Delivery and evolution plan

| Phase | Deliverable | Exit criteria | Rollback / safety control |
|---|---|---|---|
| Foundation |  |  |  |
| Thin vertical slice |  |  |  |
| Hardening |  |  |  |
| Scale/evolution |  |  |  |

## 10. Architecture review scorecard and release gates

- **Decision:** Approved / Conditionally approved / Not approved
- **Overall maturity:** Early / Guarded production / Production-ready / Reference-quality

### P0 blockers

| Finding | Required remediation or accepted exception | Owner | Deadline | Evidence required |
|---|---|---|---|---|
|  |  |  |  |  |

### P1 conditions before broad rollout

| Finding | Remediation | Owner | Deadline | Rollout guardrail |
|---|---|---|---|---|
|  |  |  |  |  |

### Dimension scores (0–4)

| Dimension | Score | Evidence / key gap |
|---|---:|---|
| Business/scope/ownership |  |  |
| Quality attributes/trade-offs |  |  |
| Boundaries/contracts/evolution |  |  |
| Data correctness/consistency |  |  |
| Reliability/recovery/overload |  |  |
| Security/privacy/supply chain |  |  |
| Operations/observability |  |  |
| Capacity/performance/cost |  |  |
| Delivery/evolution |  |  |

## 11. ADRs, risks, and validation plan

| Decision/risk | Validation experiment or review | Threshold | Owner | By when |
|---|---|---|---|---|
|  |  |  |  |  |

## 12. Decision rationale and validation evidence

- Confirmed project facts:
- Assumptions requiring validation:
- Measurements, prototypes, reviews, or tests:
- Relevant internal standards/contracts (if supplied):
