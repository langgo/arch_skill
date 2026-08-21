# Decision Making, Trade-offs, and ADRs

> This is a standalone decision method. Use project facts and validation results as evidence; it does not require downloaded articles.

## Decision protocol

Use this for decisions that constrain future architecture or are costly to reverse.

1. **Decision statement:** What decision is needed, and why now?
2. **Drivers:** Which measurable business, quality, constraint, and risk drivers matter?
3. **Options:** Include status quo/baseline and at least one viable alternative.
4. **Evaluation:** Assess each option against the same drivers.
5. **Decision:** Choose, explain the trade, and name what is deliberately not optimized.
6. **Consequences:** New operational, security, people, cost, and migration responsibilities.
7. **Validation:** What evidence can invalidate the decision and what happens then?
8. **Review trigger:** Date, scale threshold, organizational change, incident type, or cost threshold.

## Option matrix

| Dimension | Option A | Option B | Questions |
|---|---|---|---|
| Driver fit |  |  | Which quality scenario does it meet/fail? |
| Delivery |  |  | Time, skills, dependencies, migration effort? |
| Runtime |  |  | Latency, throughput, failure mode, recovery? |
| Data |  |  | Ownership, consistency, backup, reconciliation? |
| Security |  |  | New trust boundaries, identities, secrets, blast radius? |
| Operations |  |  | Alerting, on-call, upgrade/rollback, operational burden? |
| Cost |  |  | Fixed, variable, egress, storage, headroom, staffing? |
| Reversibility |  |  | Can it be piloted, replaced, or rolled back? |
| Unknowns |  |  | What needs a benchmark/prototype/review? |

Do not use an unweighted score to pretend subjective uncertainty is objective. State priorities, evidence quality, and disagreement.

## Common trade-offs

| Tension | Do not simplify it to | Better question |
|---|---|---|
| Monolith vs microservices | “microservices scale” | Which ownership/release/failure/scaling boundary justifies distributed cost? |
| Sync vs async | “async is decoupled” | Does the user need an immediate authoritative answer, and can the workflow tolerate delay/duplicates/reordering? |
| Strong vs eventual consistency | CAP slogan | What invariant exists, who owns it, how stale can a reader be, and how is divergence repaired? |
| Cache vs source-of-truth read | “cache is faster” | What staleness, invalidation, stampede, eviction and outage behaviour is acceptable? |
| Multi-region | “five nines” | Which regional failure/data-residency case must survive, at what RTO/RPO and cost? |
| Build vs buy | license/feature list | Can the team operate, secure, upgrade, exit and pay for it for its lifetime? |
| Serverless vs long-running service | “serverless is cheaper” | What are traffic shape, cold start, state/networking, limits, observability, lock-in, and total cost? |

## ADR lifecycle

- **Proposed:** decision is under review; implementation must not rely on it as settled.
- **Accepted:** current decision and its constraints are binding.
- **Superseded:** link to the successor and explain migration.
- **Deprecated:** still present, but do not extend; include removal deadline.

An ADR records a decision and its context, not a chronological design diary. Keep the detailed design elsewhere and link it. See [`../templates/adr.md`](../templates/adr.md).

## Validation hierarchy

Choose the lowest-cost evidence that can reduce the highest risk:

1. Existing production metrics, incident history, and contract/data inventory.
2. Design review with domain, security, operations, and consuming teams.
3. Thin vertical slice / compatibility contract test.
4. Benchmark/load test with representative data and failure conditions.
5. Recovery or chaos drill.
6. Controlled production rollout, feature flag, and measurable guardrails.

A proof of concept that only shows a library can run is weak evidence. A validation should test the disputed driver: tail latency, recovery time, data correctness, migration reversibility, abuse path, or total cost.
