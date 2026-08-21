#!/usr/bin/env python3
"""Download a bounded (<=100) non-duplicate batch from already cloned public repos.

The shallow clone uses Git's partial-clone filter, then this script reads only
selected Markdown/MDX/HTML/AsciiDoc blobs with `git show`. A manifest stores upstream
commit/path provenance and content hashes.
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
STATE = ROOT / ".git-batch-state.json"
EXTENSIONS = (".md", ".mdx", ".html", ".adoc")
MIN_CHARS = 500
REPOS = [
    ("/tmp/rocketmq-official", "ApacheRocketMQ/rocketmq", "docs/en/", "message-queue-and-event-driven-systems"),
    ("/tmp/pulsar-official", "apache/pulsar", "pip/", "event-streaming-and-pulsar-improvement-proposals"),
    ("/tmp/etcd-official", "etcd-io/etcd", "Documentation/", "distributed-consensus-etcd"),
    ("/tmp/envoy-official", "envoyproxy/envoy", "source/docs/", "service-proxy-routing-and-load-balancing"),
    ("/tmp/opentelemetry-docs", "open-telemetry/opentelemetry.io", "content/en/docs/", "observability-open-telemetry"),
    ("/tmp/istio-docs", "istio/istio.io", "content/en/docs/", "service-mesh-security-and-traffic-management"),
    # Search-discovered public documentation complements the initial sources:
    # messaging, ingress, eBPF networking/security, and workflow orchestration.
    ("/tmp/nats-docs", "nats-io/nats.docs", "", "nats-messaging-and-streaming"),
    ("/tmp/traefik-docs", "traefik/traefik", "docs/content/", "ingress-routing-and-edge-proxy"),
    ("/tmp/cilium-docs", "cilium/cilium", "Documentation/", "ebpf-networking-security-and-observability"),
    ("/tmp/temporal-docs", "temporalio/documentation", "", "durable-workflow-orchestration"),
    # Sources located through the subsequent web-search pass: architecture
    # decisions, decentralized storage, cloud engineering, SQL at scale.
    ("/tmp/nats-architecture", "nats-io/nats-architecture-and-design", "", "nats-architecture-and-design-decisions"),
    ("/tmp/ipfs-specs", "ipfs/specs", "", "decentralized-storage-and-content-routing"),
    ("/tmp/hashicorp-unified-docs", "hashicorp/web-unified-docs", "content/well-architected-framework/docs/docs/", "cloud-well-architected-engineering"),
    ("/tmp/cockroach-docs", "cockroachdb/docs", "src/current/v26.1/", "distributed-sql-storage-and-replication"),
    ("/tmp/vitess-docs", "vitessio/vitess", "doc/", "database-sharding-and-query-routing"),
    # A second set of web-search-discovered technical specifications and
    # data-platform references broadens storage, analytics and telemetry.
    ("/tmp/cassandra-docs", "apache/cassandra", "doc/modules/cassandra/pages/", "wide-column-distributed-database"),
    ("/tmp/iceberg-docs", "apache/iceberg", "docs/docs/", "data-lake-table-format-and-governance"),
    ("/tmp/druid-docs", "apache/druid", "docs/", "real-time-analytics-and-olap"),
    ("/tmp/otel-spec", "open-telemetry/opentelemetry-specification", "specification/", "telemetry-protocols-and-semantic-conventions"),
    ("/tmp/loki-docs", "grafana/loki", "docs/sources/", "log-aggregation-and-observability"),
    ("/tmp/jaeger-docs", "jaegertracing/jaeger", "docs/", "distributed-tracing-and-storage"),
    ("/tmp/zipkin-docs", "openzipkin/zipkin", "", "distributed-tracing-design"),
    # Sources aimed at the previously identified design-process gaps:
    # decision records, architecture documentation, DDD modelling, supply-chain
    # assurance, and standardised cloud cost data.
    ("/tmp/adr-guide", "architecture-decision-record/architecture-decision-record", "", "architecture-decision-records-and-governance"),
    ("/tmp/arc42-template", "arc42/arc42-template", "EN/adoc/", "architecture-documentation-and-quality-requirements"),
    ("/tmp/arc42-c4-example", "bitsmuggler/arc42-c4-software-architecture-documentation-example", "documentation/", "architecture-documentation-c4-and-adr-example"),
    ("/tmp/eventstorming-cheatsheet", "wwerner/event-storming-cheatsheet", "", "domain-driven-design-and-event-storming"),
    ("/tmp/slsa", "slsa-framework/slsa", "spec/", "software-supply-chain-security-and-provenance"),
    ("/tmp/focus-spec", "FinOps-Open-Cost-and-Usage-Spec/FOCUS_Spec", "specification/", "finops-cloud-cost-data-and-governance"),
    # Security architecture evidence: threat modelling, identity, tenancy,
    # zero trust, supply chain, and AI/RAG security are all first-class.
    ("/tmp/owasp-cheatsheets", "OWASP/CheatSheetSeries", "cheatsheets/", "application-security-privacy-and-threat-modeling"),
]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", repo, *args], text=True).strip()


def normalize(data):
    text = data.decode("utf-8", "ignore").lower()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"\s+", " ", text).strip()


def digest(data):
    return hashlib.sha256(normalize(data).encode()).hexdigest()


def load_json(path, fallback):
    return json.loads(path.read_text()) if path.exists() else fallback


def local_hashes():
    found = set()
    for path in SOURCES.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix.lower() in EXTENSIONS:
            try:
                found.add(digest(path.read_bytes()))
            except OSError:
                pass
    return found


def paths(repo, prefix):
    all_paths = git(repo, "ls-tree", "-r", "--name-only", "HEAD").splitlines()
    return sorted(p for p in all_paths if p.startswith(prefix) and p.lower().endswith(EXTENSIONS))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("round", type=int)
    p.add_argument("--limit", type=int, default=100)
    a = p.parse_args()
    if not 1 <= a.limit <= 100:
        raise SystemExit("--limit must be in 1..100")
    state = load_json(STATE, {"sources": [], "rounds": []})
    used = set(state["sources"])
    known = local_hashes()
    trees = []
    for clone, upstream, prefix, domain in REPOS:
        trees.append((clone, upstream, domain, paths(clone, prefix), git(clone, "rev-parse", "HEAD")))

    records = []
    out_dir = SOURCES / "web-search-rounds" / f"round-{a.round:02d}"
    out_dir.mkdir(parents=True, exist_ok=True)
    skipped = 0
    for i in range(max(len(t[3]) for t in trees)):
        for clone, upstream, domain, files, commit in trees:
            if i >= len(files):
                continue
            path = files[i]
            source = f"https://github.com/{upstream}/blob/{commit}/{path}"
            if source in used:
                continue
            data = subprocess.check_output(["git", "-C", clone, "show", f"HEAD:{path}"])
            if len(normalize(data)) < MIN_CHARS:
                skipped += 1
                continue
            sha = digest(data)
            if sha in known:
                skipped += 1
                continue
            destination = SOURCES / "web-search-rounds" / upstream.replace("/", "__") / Path(path)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                skipped += 1
                used.add(source)
                continue
            destination.write_bytes(data)
            records.append({"title": Path(path).name, "repository": upstream, "commit": commit,
                            "relative_path": path, "domain": domain, "source_url": source,
                            "local_path": str(destination.relative_to(ROOT)), "sha256": sha})
            used.add(source)
            known.add(sha)
            if len(records) == a.limit:
                break
        if len(records) == a.limit:
            break

    manifest = {"round": a.round, "limit": a.limit, "downloaded": len(records),
                "skipped_duplicate_or_short": skipped, "articles": records}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    state["sources"] = sorted(used)
    state["rounds"].append({"round": a.round, "downloaded": len(records), "manifest": str((out_dir / 'manifest.json').relative_to(ROOT))})
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"round": a.round, "downloaded": len(records), "skipped": skipped}, ensure_ascii=False))

if __name__ == "__main__":
    main()
