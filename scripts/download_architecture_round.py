#!/usr/bin/env python3
"""Download one bounded, deduplicated batch of public architecture documents.

Each invocation downloads at most --limit documents and records a manifest.  It
uses the GitHub API only to enumerate repository trees, and raw.githubusercontent
for document bodies.  Content hashes are checked against the entire local corpus.
"""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
STATE = ROOT / ".download-state.json"
USER_AGENT = "arch-skill-article-collector/1.0 (+public educational archive)"

# Ordered so batches intentionally span different architectural domains.
REPOS = [
    # Java/backend foundations and distributed-system implementation.
    ("Snailclimb/JavaGuide", "main", "docs/", "java-backend-data-and-distributed-systems"),
    # High-concurrency, middleware, MQ, cache, search, and data engineering.
    ("doocs/advanced-java", "main", "docs/", "high-concurrency-middleware-and-data"),
    # Operating systems, networking, databases, and algorithm fundamentals.
    ("CyC2018/CS-Notes", "master", "docs/", "cs-foundations-networking-databases"),
    # Cloud-native workloads, service operations, and reliability techniques.
    ("kubernetes/website", "main", "content/en/docs/", "cloud-native-kubernetes-operations"),
    # Metrics, alerting, and operational monitoring architecture.
    ("prometheus/docs", "main", "content/docs/", "observability-monitoring"),
    # Database/cache commands, data models, and deployment reference material.
    ("redis/redis-doc", "master", "", "redis-data-store-and-caching"),
    # Event streaming and message-queue architecture documentation.
    ("apache/pulsar", "master", "site2/", "event-streaming-and-messaging"),
    # Reliable asynchronous messaging, topic routing, and MQ operational design.
    ("apache/rocketmq", "develop", "docs/", "message-queue-and-event-driven-systems"),
]
VALID_SUFFIXES = (".md", ".mdx", ".html")
MIN_CHARS = 500


def get(url):
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    with urlopen(req, timeout=45) as response:
        return response.read()


def normalize(data):
    text = data.decode("utf-8", "ignore").lower()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def content_hash(data):
    return hashlib.sha256(normalize(data).encode()).hexdigest()


def safe_path(repo, path):
    # The repo and exact upstream relative path make provenance obvious,
    # while preventing path traversal in remotely supplied names.
    clean = Path(*[part for part in path.split("/") if part not in ("", ".", "..")])
    return SOURCES / "web-search-rounds" / repo.replace("/", "__") / clean


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text())
    return {"downloaded_urls": [], "rounds": []}


def all_local_hashes():
    hashes = set()
    for path in SOURCES.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix.lower() in VALID_SUFFIXES:
            try:
                hashes.add(content_hash(path.read_bytes()))
            except OSError:
                pass
    return hashes


def candidates():
    trees = []
    for repo, branch, prefix, domain in REPOS:
        api = f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1"
        try:
            tree = json.loads(get(api))
        except Exception:
            # Public search/API services can rate-limit an individual request.
            # Skip that source this round; prior downloaded sources remain
            # available and a later round retries it without duplicates.
            continue
        if tree.get("truncated"):
            raise RuntimeError(f"GitHub tree was truncated: {repo}")
        paths = [
            item["path"] for item in tree.get("tree", [])
            if item.get("type") == "blob"
            and item["path"].startswith(prefix)
            and item["path"].lower().endswith(VALID_SUFFIXES)
        ]
        trees.append((repo, branch, domain, sorted(paths)))

    # Round-robin sources instead of exhausting one repository.  This makes
    # every bounded batch intentionally cover multiple architectural domains.
    max_paths = max((len(paths) for _, _, _, paths in trees), default=0)
    for index in range(max_paths):
        for repo, branch, domain, paths in trees:
            if index < len(paths):
                yield repo, branch, paths[index], domain


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("round", type=int)
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        raise SystemExit("--limit must be between 1 and 100")

    state = load_state()
    known_urls = set(state["downloaded_urls"])
    hashes = all_local_hashes()
    selected, skipped_same, skipped_short, failures = [], 0, 0, []
    target_dir = SOURCES / "web-search-rounds" / f"round-{args.round:02d}"
    target_dir.mkdir(parents=True, exist_ok=True)

    for repo, branch, path, domain in candidates():
        # Keep a technical article corpus rather than general repository
        # process, translation/navigation, or author-biography material.
        lower_path = path.lower()
        excluded = (
            "readme", "contributing", "code_of_conduct", "changelog",
            "release-notes", "about-the-author", "ai-coding", "assets/",
            "community/", "blog/", "case-studies/", "zh-cn/", "ja/",
        )
        if any(marker in lower_path for marker in excluded):
            continue
        raw = f"https://raw.githubusercontent.com/{repo}/{branch}/{quote(path)}"
        if raw in known_urls:
            continue
        try:
            body = get(raw)
        except Exception as error:
            failures.append({"url": raw, "error": str(error)})
            continue
        if len(normalize(body)) < MIN_CHARS:
            skipped_short += 1
            continue
        digest = content_hash(body)
        if digest in hashes:
            skipped_same += 1
            continue
        destination = safe_path(repo, path)
        if destination.exists():
            # A state-less recovery: existing files are part of the corpus and
            # therefore should not be overwritten.
            skipped_same += 1
            known_urls.add(raw)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(body)
        selected.append({
            "title": path.rsplit("/", 1)[-1], "repository": repo,
            "branch": branch, "relative_path": path, "domain": domain,
            "source_url": raw, "local_path": str(destination.relative_to(ROOT)),
            "sha256": digest,
        })
        hashes.add(digest)
        known_urls.add(raw)
        if len(selected) >= args.limit:
            break
        time.sleep(0.08)

    (target_dir / "manifest.json").write_text(json.dumps({
        "round": args.round, "limit": args.limit, "downloaded": len(selected),
        "deduplicated_by_content": skipped_same, "skipped_too_short": skipped_short,
        "failures": failures, "articles": selected,
    }, ensure_ascii=False, indent=2) + "\n")
    state["downloaded_urls"] = sorted(known_urls)
    state["rounds"].append({"round": args.round, "downloaded": len(selected), "manifest": str((target_dir / 'manifest.json').relative_to(ROOT))})
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"round": args.round, "downloaded": len(selected), "deduped": skipped_same, "short": skipped_short, "failures": len(failures)}, ensure_ascii=False))

if __name__ == "__main__":
    main()
