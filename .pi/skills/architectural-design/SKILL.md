---
name: architectural-design
description: Designs or reviews practical software architecture from a real business scenario. Use when the user asks for system architecture, technical方案, system design, architecture review, service decomposition, domain modelling/DDD, microservice vs monolith choice, data consistency, availability, scalability, security, cost, migration, or an architecture decision record (ADR). Produces requirements, quality-attribute scenarios, domain boundaries, alternatives and trade-offs, architecture views, risk controls, and a phased delivery plan rather than a generic technology stack.
license: Proprietary distilled architecture guidance for local use
compatibility: Self-contained; requires no downloaded corpus, network access, or external command.
metadata:
  methodology: "Standalone synthesis of architecture methods, distributed-systems patterns, security, operations, and domain design"
---

# Architectural Design

Use this skill to turn a concrete business problem into an **evidence-based, evolvable architecture**. Its bundled references are a pattern and decision library; they are not a license to paste a fashionable stack into every design.

> **Core rule:** Architecture is a set of consequential decisions and constraints that make business goals and quality attributes achievable over time. Start from objectives, constraints, and failure modes — not Kubernetes, Kafka, microservices, or any other solution.

## Operating principles

1. **Business first.** State the user outcome, business capability, value flow, ownership, and success metric before selecting technology.
2. **Requirements before components.** Distinguish functional requirements (FR), quality attributes/non-functional requirements (NFR), constraints, and assumptions. A feature list alone cannot determine an architecture.
3. **Every architecture is a trade-off.** For consequential decisions, present at least two credible options, the gains/losses, and the reason for the chosen option.
4. **Prefer the simplest reversible design.** Do not introduce a distributed boundary until independent ownership, release cadence, scaling, reliability isolation, compliance, or data ownership warrants it.
5. **Make uncertainty explicit.** Do not invent traffic, RTO/RPO, consistency, data classification, budget, team capacity, or regulatory requirements. Ask, label assumptions, then show how they change the design.
6. **Design operations and security as architecture.** SLOs, telemetry, deployment/rollback, incident response, threat model, authorization, data lifecycle, and cost controls belong in the first design.
7. **Design for evolution.** State seams, compatibility policy, data migration/backfill/reconciliation plan, deprecation plan, and what triggers the next architecture stage.
8. **Evidence over authority.** Ground important decisions in requirements, measurements, incident history, prototypes, and tests. A technology's popularity or a reference architecture is not proof that it fits the scenario.

## Scale the process to the request

| Request type | Minimum output |
|---|---|
| Quick consultation / a single decision | Decision framing, assumptions, 2+ options, recommendation, risks, validation experiment |
| New service or feature | Requirements/NFRs, domain boundary, context/container view, key flows, data/API choices, operating and security baseline |
| Cross-domain / high-risk system | Full workflow below, ADRs, C4 views, quality scenarios, threat model, capacity/cost model, migration and staged roadmap |
| Existing-system review | Current-state model, risks/anti-patterns, prioritized target state, migration seams, measurable remediation plan |

Do not inflate a small feature into a 50-page design. Conversely, do not call a diagram an architecture for a payment, identity, data-platform, regulated, or multi-region system.

## Workflow

Follow these stages in order. Use the templates in [`templates/`](templates/) and detailed guidance in [`references/`](references/).

### 0. Frame the engagement

Identify whether the user needs a greenfield design, a change to an existing system, an architecture review, or a specific decision.

Collect or explicitly assume:

- Users, actors, jobs-to-be-done, business outcome, success metric, and time horizon.
- Critical user journeys and what is explicitly out of scope.
- Delivery constraints: team topology/skills, deadline, legacy dependencies, deployment environment, vendor policy, budget.
- Scale: active users, peak read/write QPS/TPS, payload sizes, data growth, concurrency, geography, traffic shape.
- Quality goals: latency percentiles, availability/SLO, RTO, RPO, durability, consistency, privacy, auditability, accessibility, maintainability.
- Existing interfaces, data stores, integration contracts, and irreversible constraints.

Ask only the highest-leverage unanswered questions. If the user wants an immediate proposal, add an **Assumptions** section and make each assumption testable.

### 1. Convert needs into architecture drivers

Write a concise problem statement, then classify inputs:

- **FR:** observable behaviours/capabilities.
- **NFR / quality attributes:** measurable properties and priority order.
- **Constraints:** mandated platforms, regulations, budget, team or deadline limits.
- **Architectural drivers:** requirements whose failure materially changes the design.
- **Quality-attribute scenarios:** `source → stimulus → environment → artifact → response → response measure`.

Example: “During a 10× flash-sale peak, the checkout API maintains p99 < 400 ms for accepted requests; overload is admitted or rejected predictably without duplicate orders.”

Do not use “high availability”, “low latency”, “scalable”, or “secure” without a target, a workload, and a failure boundary.

### 2. Model the domain before the deployment

Create the smallest useful business model:

1. List actors, commands, events, policies/rules, entities/value objects, and external systems for each critical journey.
2. Divide domains into **core**, **supporting**, and **generic** subdomains.
3. Propose bounded contexts around language, business invariants, data ownership, transaction boundaries, and team ownership — not database table names.
4. Publish a context map: upstream/downstream relation, contract, protocol, data ownership, and anti-corruption boundary where legacy/external semantics leak.
5. For every state-changing journey, identify the invariant, authority, idempotency key, state machine, and compensation/reconciliation need.

A bounded context may be a module in a modular monolith. A service boundary is a later deployment decision, not the starting point.

### 3. Explore options and make the decision

For each consequential choice, compare a baseline and alternatives against the drivers. Typical choices:

- Modular monolith vs independently deployed services.
- Synchronous request/response vs asynchronous event/workflow orchestration.
- Relational, document, KV, search, time-series, graph, or object storage.
- Strong transaction vs saga/outbox/eventual consistency and reconciliation.
- Single region/AZ vs multi-AZ vs multi-region; active/passive vs active/active.
- Build vs buy vs managed service.

Use an explicit decision table. Include **operational and organizational cost**, not only technical elegance. Record a decision when it is costly to reverse, constrains later work, or depends on assumptions likely to change. See [`references/decision-making.md`](references/decision-making.md).

### 4. Describe the architecture in views, not one overloaded diagram

Use C4-like views selectively:

1. **System context:** people and neighbouring systems; trust and ownership boundaries.
2. **Container view:** deployable/runnable units, responsibilities, protocols, data stores, and external dependencies.
3. **Component view:** only for complex containers or critical logic.
4. **Deployment view:** regions/AZs/clusters/networks, runtime dependencies, scaling and failover boundaries.
5. **Runtime views:** sequence/state diagrams for the critical write, read, failure, and recovery paths.
6. **Data view:** system of record, read models, ownership, classification, retention, replication, backup, and lineage.

Every arrow must say what travels, through which contract/protocol, whether it is sync/async, and its failure/timeout/retry semantics.

### 5. Design the hard paths deliberately

For each critical flow specify:

- **API and contracts:** command/query semantics, versioning, compatibility, pagination, error model, idempotency, authentication/authorization.
- **Data and consistency:** source of truth, schema ownership, transaction boundary, isolation, replicas, cache policy/invalidation, ordering, deduplication, replay, audit/reconciliation.
- **Async processing:** delivery assumption (normally at-least-once), consumer idempotency, retries/backoff/jitter, poison-message policy, DLQ, ordering key, observability, backpressure.
- **Reliability:** timeouts, retry budget, circuit breaking, bulkheads, load shedding, graceful degradation, rate limiting, health checks, disaster/failover behaviour.
- **Security and privacy:** assets, actors, trust boundaries, abuse cases, STRIDE-style threats, least privilege, secrets, encryption, tenancy isolation, logging/redaction, retention/deletion.
- **Operations:** SLI/SLO/error budget, structured logs, metrics, traces/context propagation, dashboards, actionable alerts, runbooks, deploy strategy, rollback and feature flags.
- **Performance and cost:** capacity assumptions, bottleneck/queue analysis, cache/connection/concurrency limits, storage/egress/managed-service cost drivers, cost ownership and budget alarms.

### 6. Validate and review before committing

Turn uncertainty into an experiment. For the top risks, provide a validation plan with owner, threshold, evidence, and decision consequence:

- load/capacity test for latency/throughput;
- failure injection and restore/failover drill;
- threat-model review and security test;
- data migration rehearsal plus reconciliation;
- prototype/benchmark for disputed component choices;
- API consumer compatibility test;
- cost forecast with a realistic peak profile.

Then apply [`references/architecture-review-scorecard.md`](references/architecture-review-scorecard.md): score applicable dimensions, identify P0/P1 gates, and conclude **Approved**, **Conditionally approved**, or **Not approved**. Never average away a P0 risk.

### 7. Deliver an executable plan

End every substantial design with:

- chosen architecture and explicitly rejected alternatives;
- ADR list and owners;
- phased implementation plan: foundation → thin vertical slice → hardening → scale/automation;
- migration/rollback and data-backfill plan;
- open questions and decision deadlines;
- measurable acceptance criteria (SLO, data correctness, security, cost, operability).

## Required response structure

Unless the user asks for a shorter answer, produce these headings:

1. **Executive summary** — business outcome and recommendation.
2. **Scope, assumptions, and open questions**.
3. **Architecture drivers** — FR, NFR, constraints, ranked quality scenarios.
4. **Domain and ownership model**.
5. **Options and trade-offs** — include rejected options.
6. **Recommended architecture** — views plus critical flows.
7. **Data, integration, and consistency model**.
8. **Security, reliability, observability, and operations**.
9. **Capacity, cost, and delivery plan**.
10. **Architecture review scorecard and release gates** — P0/P1 findings, owners, and deadlines.
11. **Risks, validation plan, ADRs, and next decisions**.
12. **Decision rationale and validation evidence** — assumptions, measurements, prototypes, reviews, and tests that support the proposal.

Use Mermaid only when it clarifies a view. Before emitting Mermaid, load and follow the `validating-mermaid-diagrams` skill when it is available.

## Standalone use and evidence workflow

This skill is self-contained: it does **not** read `sources/`, require a downloaded article corpus, call a search command, or rely on network access. Its bundled references contain the distilled methods, decision cards, and domain playbooks needed for a first-principles design.

For every consequential decision:

1. Match the scenario to [`references/decision-cards.md`](references/decision-cards.md).
2. Load [`references/domain-playbooks.md`](references/domain-playbooks.md) when the request concerns a known business domain.
3. Use [`references/architecture-handbook.md`](references/architecture-handbook.md) for detailed standalone patterns and checklists.
4. Use [`references/capacity-cost-toolkit.md`](references/capacity-cost-toolkit.md) whenever scale, latency, queueing, storage, recovery, or cost affects a choice.
5. Scan [`references/anti-patterns.md`](references/anti-patterns.md) for relevant failure modes and remediation.
6. Separate **known facts**, **assumptions**, and **recommendations**.
7. Define the specific proof that would validate or invalidate the recommendation: measurement, contract test, load test, recovery drill, security review, migration rehearsal, or controlled rollout.
8. Apply [`references/architecture-review-scorecard.md`](references/architecture-review-scorecard.md) for any production-impacting or high-risk proposal.

If the user supplies project documents, code, production data, vendor contracts, or internal standards, use those as scenario-specific evidence. Do not claim external research or cite unavailable articles.

## Guardrails and common failure modes

- Never prescribe microservices merely for “scalability”; quantify the independent scaling/ownership/failure-isolation driver and account for distributed-systems overhead.
- Never promise exactly-once end-to-end delivery without specifying the scope, durable state, idempotency, and failure model. Default to at-least-once plus idempotent handling and reconciliation.
- Never hide consistency behind “eventual consistency”; name the stale-read window, invariant owner, user-visible behaviour, repair path, and monitoring.
- Never treat retries as harmless; bound attempts/time, use backoff/jitter, ensure idempotency, and protect downstreams with budgets/circuit breaking.
- Never put a shared database behind “microservices” without an explicit transitional ownership and extraction plan.
- Never treat an availability percentage as a design. Define dependency SLOs, maintenance policy, RTO/RPO, failure domains, and recovery tests.
- Never add security at the end. Threat-model trust boundaries and data classification before contracts and storage are fixed.
- Never write vague acceptance criteria. Replace “fast”, “highly available”, and “secure” with measures and test methods.
- Never make a recommendation based only on nominal load. Address traffic spikes, partial failure, dependency degradation, deployment and recovery.
- Do not expose secrets, personal data, credentials, or internal topology unnecessarily in architecture artifacts.

## References and templates

- [`references/design-method.md`](references/design-method.md) — detailed method and quality scenarios.
- [`references/decision-making.md`](references/decision-making.md) — ADR, option matrix, and decision heuristics.
- [`references/domain-and-systems.md`](references/domain-and-systems.md) — domain, data, integration, reliability, security, and operations patterns.
- [`references/architecture-handbook.md`](references/architecture-handbook.md) — standalone pattern language, failure modes, and checklists.
- [`references/decision-cards.md`](references/decision-cards.md) — condition → option → risk → validation cards for recurrent decisions.
- [`references/domain-playbooks.md`](references/domain-playbooks.md) — domain-specific discovery, invariants, controls, and validation checklists.
- [`references/capacity-cost-toolkit.md`](references/capacity-cost-toolkit.md) — workload, queue, storage, recovery, and unit-cost estimation toolkit.
- [`references/anti-patterns.md`](references/anti-patterns.md) — symptoms → failure mode → remediation → verification cards.
- [`references/architecture-review-scorecard.md`](references/architecture-review-scorecard.md) — production readiness scoring and P0/P1 gates.
- [`templates/architecture-design.md`](templates/architecture-design.md) — full design document scaffold.
- [`templates/adr.md`](templates/adr.md) — concise architecture decision record.
