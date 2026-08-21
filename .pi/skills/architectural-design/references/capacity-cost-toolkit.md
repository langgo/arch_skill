# Capacity, Performance, and Cost Toolkit

Use this toolkit to make estimates transparent and testable. It provides planning equations and sanity checks, not exact sizing. Replace assumptions with measurements as early as possible.

## 1. Build a workload model

Make a table per critical journey, not one global QPS number.

| Variable | Symbol | Example / note |
|---|---|---|
| Active users/tenants | `U` | Concurrently active, not registrations |
| Requests per active user per interval | `r` | Separate reads, writes, background actions |
| Interval | `T` | seconds/hour/day |
| Average arrival rate | `λ_avg` | `U × r / T` |
| Peak multiplier | `B` | Peak/average; include campaign, batch, retry effects |
| Peak arrival rate | `λ_peak` | `λ_avg × B` |
| Payload size | `P` | Use p50 and p95/p99 separately where material |
| Mean service time | `W_avg` | End-to-end or per resource, seconds |
| Tail service time | `W_p99` | Validate against target, not only mean |
| Read/write ratio | `R:W` | By storage/endpoint, not just application total |
| Growth rate | `g` | Per day/month/year, include retention |
| Failure headroom | `H` | Capacity reserved after losing an instance/AZ/dependency share |

### Peak calculation

```text
λ_avg  = U × r / T
λ_peak = λ_avg × B
```

If traffic is bursty, measure the arrival distribution by minute/second. A daily total divided by 86,400 is not a capacity plan.

## 2. Concurrency and queueing sanity checks

### Little's Law

```text
L = λ × W
```

Where:

- `L` = average in-flight work/concurrency,
- `λ` = arrival/completion rate per second,
- `W` = average time in system in seconds.

Example: 500 requests/s with 120 ms average end-to-end time needs roughly `500 × 0.12 = 60` concurrent requests. This does **not** mean exactly 60 threads/pods; it is a consistency check for in-flight limits, pool sizes, and queue behavior.

### Utilization guardrail

For a resource with service capacity `μ`:

```text
utilization ρ = λ / μ
```

As `ρ` approaches 1, queueing and tail latency rise sharply. Do not plan a critical resource to run indefinitely at 100% nominal utilization. Set a target utilization/headroom based on burst, variability, recovery needs, and autoscaling delay; validate with load tests.

### Queue recovery time

For a backlog `Q`, incoming rate `λ_in`, and sustained completion rate `μ`:

```text
net drain rate = μ - λ_in
recovery time  = Q / (μ - λ_in)   if μ > λ_in
```

If `μ ≤ λ_in`, the queue never recovers. This is the key check for retry storms, message backlogs, migrations, and event replays.

### Queue memory/disk estimate

```text
queue storage ≈ message_count × (payload_bytes + metadata_bytes) × replication_factor
```

Use p95 payload and include headers, indexing, retention, compaction, and operating headroom. A queue's storage limit is not its safe operating limit; queue age and recovery time matter.

## 3. Compute and instance estimates

For each service, measure or estimate service rate under a representative workload:

```text
required instances ≈ ceil(λ_peak / (safe_rps_per_instance × available_fraction))
```

Where `available_fraction` reflects headroom after desired utilization, planned maintenance, and failure-domain loss. Instead of guessing `safe_rps_per_instance`, obtain it from a benchmark that includes realistic CPU, memory, connection, serialization, downstream, and payload conditions.

### N+1 style availability check

If `N` instances serve peak load and one failure must be tolerated:

```text
safe_rps_per_instance × (N - 1) ≥ λ_peak
```

For an AZ failure, calculate with the surviving capacity rather than a single instance. This converts an availability statement into a capacity requirement.

### Autoscaling check

Autoscaling helps only if:

```text
time_to_detect + time_to_schedule + time_to_start + time_to_warm
< time_until_saturation
```

If startup/warmup is slower than the burst, use admission control, queueing, pre-warmed capacity, caching, or load shedding; do not assume autoscaling saves the request path.

## 4. Network, storage, and retention

### Network throughput

```text
bytes_per_second = requests_per_second × average_payload_bytes
bits_per_second  = bytes_per_second × 8
```

Apply separately to ingress, egress, fan-out, replication, cross-region traffic, logs/traces, and retries. A service with a fan-out of 5 at 10 KB/request produces roughly 5× the downstream payload before retries and protocol overhead.

### Storage growth

```text
daily_raw_data       = events_per_day × avg_record_bytes
daily_stored_data    = daily_raw_data × replication_factor × index_or_format_multiplier
total_retained_data  ≈ Σ(daily_stored_data for retention period) + backfill/headroom
```

Include indexes, WAL/journal, compaction overhead, backups, replicas, tombstones, encryption overhead, and data retained for replay/audit. Use different values for hot, warm, archive, and backup tiers.

### Backup and restore

```text
restore throughput required ≥ recoverable_data_size / RTO
```

A backup plan is insufficient until restore throughput, dependency availability, credentials, runbook, and integrity verification are demonstrated.

## 5. Cache model

| Metric | Formula / question |
|---|---|
| Origin load after cache | `origin_qps = total_qps × (1 - hit_rate)` |
| Miss amplification | Is one miss deduplicated/coalesced, or can many requests stampede the origin? |
| Freshness | What maximum stale duration is acceptable by data type? |
| Capacity | How many keys, bytes/key, eviction metadata, replicas, and hot-key headroom? |
| Failure | Can application bypass cache safely? What protects the origin during cache outage? |

A 95% hit rate at 20,000 QPS still produces 1,000 QPS to the origin. Plan the origin for cold-cache, invalidation storm, and cache outage conditions if user traffic must continue.

## 6. Data partition and hot-key model

For a partitioned data store, calculate not just average data/node but skew:

```text
average_partition_load = total_load / partition_count
hot_partition_load     = average_partition_load × skew_factor
```

Identify keys with celebrity tenants, global counters, flash-sale items, time buckets, or sequential IDs. Mitigations may include key salting, sharded counters, per-tenant quotas, request coalescing, asynchronous aggregation, precomputation, or moving a hot workload to a dedicated partition. Every mitigation changes read/write/reconciliation behavior; document it.

## 7. Latency budget

Allocate the end-to-end p99 target across components, leaving margin for variation:

| Segment | p99 budget | Measurement |
|---|---:|---|
| Edge/auth |  |  |
| Application compute |  |  |
| Database/cache |  |  |
| Remote dependency |  |  |
| Serialization/network |  |  |
| Contingency |  |  |
| **End-to-end target** |  |  |

Do not add p99 values as if they were independent without examining correlation and concurrency, but a budget makes hidden latency consumers visible. A dependency with a timeout larger than the caller's remaining budget is a design error.

## 8. Cost model

### Total cost of ownership

```text
TCO = compute
    + managed-service baseline and usage
    + storage and backup
    + network/egress
    + observability ingestion and retention
    + resilience/DR headroom
    + nonproduction environments
    + licenses/support
    + people and operational effort
```

### Unit economics

Choose a business-aligned denominator:

```text
cost_per_order         = attributable_monthly_cost / completed_orders
cost_per_active_tenant = attributable_monthly_cost / active_tenants
cost_per_million_calls = attributable_monthly_cost / (API_calls / 1,000,000)
cost_per_GB_month      = storage_related_cost / retained_GB_month
cost_per_AI_task       = model + retrieval + tool + infrastructure cost / completed_tasks
```

Segment costs by tenant, product, environment, region, capability, and owner where feasible. A global monthly bill cannot drive a local architecture decision.

### Cost decision checklist

- Is cost driven by baseline capacity, usage, retention, egress, redundancy, or humans?
- What cost rises with traffic, data age, tenants, regions, or failure tolerance?
- What is the cost of a 10× burst, full replay, restore, or incident?
- Which resources can scale down safely, and which need warm headroom?
- Are commitment/reservation discounts compatible with uncertainty and lock-in risk?
- Which owner sees and acts on budget/anomaly signals?

## 9. Validation plan template

| Hypothesis | Test setup | Pass threshold | Failure observation | Decision consequence | Owner/date |
|---|---|---|---|---|---|
| One instance handles safe rate | representative traffic/data/dependencies | p99, errors, CPU/memory, pool saturation below thresholds | queue growth, error increase, tail breach | add capacity, optimize, shed load, or change design |  |
| Queue drains after outage | inject producer/consumer disruption | backlog age returns below SLO in X | `μ ≤ λ_in`, DLQ growth | add capacity/priority/limits or revise recovery target |  |
| Restore meets RTO/RPO | restore representative backup to clean environment | data integrity and service ready before RTO | missing data, credentials, throughput limit | change backup/topology/runbook |  |
| Cost meets unit target | forecast with peak/retention/DR | cost/unit below budget | egress/logging/replicas dominate | optimize retention/topology/pricing |  |

## 10. Common estimation failures

- Average QPS substituted for peak/burst traffic.
- CPU-only sizing while ignoring connection, I/O, locks, memory, and downstream limits.
- A queue treated as a solution without drain-rate/recovery calculation.
- Replica count chosen without a failure-domain capacity check.
- Cache hit rate assumed without cold-cache and outage test.
- Storage estimate excluding indexes, replication, backup, retention, and replay.
- Cost estimate excluding egress, observability, nonproduction, DR, and operations.
- Benchmark executed with synthetic tiny payloads, warm cache, no auth, no downstream, and no failure conditions.
