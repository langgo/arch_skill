# Domain Architecture Playbooks

> Standalone domain checklists distilled into this skill. They are discovery and risk checklists, not assumed business truth. Ask the domain owner to confirm rules, legal obligations, terminology, and exception handling.

## Payments, wallet, settlement, and ledger

### Model first

- Money representation/currency/rounding, authorization vs capture vs refund, fees, reversal/chargeback, payout/settlement, ledger posting, balance availability, and reconciliation cut-off.
- State machine and authoritative ledger; distinguish business order state, payment attempt state, provider state, and accounting state.

### Non-negotiable questions

- What operation may happen at most once? What is the idempotency scope and retention period?
- What is the source of truth after a timeout or provider webhook disagreement?
- Which entries are immutable? How are corrections represented?
- Which regulatory, PCI, audit, retention, and segregation-of-duty controls apply?

### Architecture controls

Idempotency result store, local atomic write/outbox, provider webhook verification, append-only/auditable ledger as appropriate, durable workflow, duplicate/out-of-order event handling, daily/intraday reconciliation, suspense/manual repair queue, precise monetary types, and least-privilege operator workflows.

### Validate

Duplicate/late webhook, provider timeout after commit, double submit, partial refund, retry after ambiguous response, reconciliation mismatch, audit query, and ledger restoration.

## Commerce, order, inventory, reservation, and fulfilment

### Model first

Order lifecycle, inventory ownership, allocation/pre-reservation, reservation expiry, oversell policy, price/promotion snapshot, cancellation/return, fulfilment handoff, and customer-visible pending states.

### Architecture controls

Make a single authority responsible for allocatable inventory; use conditional update/transactional reservation where required; model expiry explicitly; propagate changes via outbox/events; idempotent order submission; reconcile order, reservation, payment, and fulfilment states.

### Validate

Concurrent purchase/last unit, reservation expiry race, payment success after cancellation, stock correction, duplicate order request, peak sale overload, and backfill after event outage.

## SaaS organisation, identity, permissions, and billing

### Model first

Tenant/organization hierarchy, membership, role/policy, resource ownership, entitlement/plan, quota/meter, delegated administration, suspension/deletion/export, and support/operator boundary.

### Architecture controls

Tenant context propagated end-to-end, policy enforcement near resource, immutable audit for administration, quotas at costly boundaries, tenant-aware cache/search/events, entitlement versioning, and data lifecycle per tenant.

### Validate

Tenant ID tampering, role change while a request is in flight, quota exhaustion, export/delete correctness, support impersonation audit, mixed-tenant search/cache result, and plan downgrade.

## Messaging, notification, and communication

### Model first

Recipient identity/consent, channel preference, message template/version, delivery intent, provider attempt, delivery receipt, suppression/opt-out, rate/priority, retry window, and compliance retention.

### Architecture controls

Durable intent before delivery, idempotency by intent/recipient/channel, per-channel/provider bulkheads, quota/rate control, provider webhook validation, DLQ/manual replay, content/PII policy, and delivery metrics separated from business completion.

### Validate

Provider timeout/duplicate receipt, opt-out race, provider outage, retry storm, template rollback, one recipient receiving multiple copies, and high-priority traffic during bulk send.

## Search, feed, recommendation, and analytics read models

### Model first

Authoritative source, projection/index owner, freshness SLO, ranking version, personalization/privacy limits, rebuild/backfill, deletion propagation, and fallback behaviour.

### Architecture controls

Async projection with version/watermark, replayable source or rebuild path, dual-index rollout, stale-result disclosure where necessary, cache and hot-key protections, authorization-aware filtering, deletion propagation and reconciliation.

### Validate

Lost/duplicate/out-of-order event, full reindex, schema/ranking upgrade, source/index mismatch, deletion within policy window, hot query, and degraded source/index behavior.

## AI / RAG / Agent systems

### Model first

User/task authority, knowledge scope, data classification, retrieval corpus ownership, prompt/template version, model/version, tools/actions, approval threshold, evaluation metric, and audit retention.

### Architecture controls

Retrieve only authorized documents before prompt construction; separate policy enforcement from model reasoning; restrict tool capabilities and parameters; code-validate structured output; route consequential operations through confirmation/workflow; record redacted trace/evaluation data; use cost/rate budgets and emergency kill switch.

### Validate

Indirect prompt injection in retrieved content, cross-tenant retrieval, tool privilege escalation, unsafe output, model fallback, hallucination/quality regression, data deletion from index, and runaway token/tool spend.

## Data platform and real-time analytics

### Model first

Data owner and contract, event/schema version, latency/freshness target, correctness semantics, late-arriving data, replay/backfill, lineage, retention, access classification, and consumer ownership.

### Architecture controls

Schema compatibility policy, durable raw/authoritative layer where required, idempotent or deduplicated ingestion, watermark/late-data policy, lineage/catalog, quality checks, partition lifecycle, access controls, and cost attribution.

### Validate

Schema evolution, replay, duplicate/late event, backfill at production volume, correction propagation, access revocation, partition hot spot, and cost spike.
