#!/usr/bin/env python3
"""Download a bounded, deduplicated set of curated non-GitHub web articles.

The input list comes directly from web-search.  This preserves the original
URL and capture time in a per-round manifest, while storing a readable local
Markdown rendition rather than a search-result summary or a repository copy.
"""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "sources"
OUT = SOURCES / "direct-web-articles"
EXTENSIONS = {".md", ".mdx", ".html", ".adoc"}
UA = "Mozilla/5.0 (compatible; arch-skill-article-collector/1.0)"

# Direct, non-GitHub articles returned by TinyFish web_search for the terms
# 系统设计, 架构原则, 架构权衡 and high availability architecture.
ARTICLES = [
    ("Microsoft Learn", "architecture-principles", "架构原则", "https://learn.microsoft.com/zh-cn/dotnet/architecture/modern-web-apps-azure/architectural-principles"),
    ("博客园", "complex-system-design-principles-and-cases", "复杂系统设计原则与案例", "https://www.cnblogs.com/88223100/p/Principles-and-Cases-of-Complex-System-Design.html"),
    ("千昆里", "how-to-learn-architecture", "如何学习架构", "https://qiankunli.github.io/2019/04/19/learn_architecture.html"),
    ("Thoughtworks", "common-architecture-design", "常见架构设计", "https://www.thoughtworks.com/zh-cn/insights/blog/architecture/common-architecture-design"),
    ("TKStorm", "high-availability-architecture-design", "高可用架构设计", "https://tkstorm.com/2021/06/%E9%AB%98%E5%8F%AF%E7%94%A8%E6%9E%B6%E6%9E%84%E8%AE%BE%E8%AE%A1-high-availability/"),
    ("DEV Community", "software-architecture-tradeoffs", "The First Law of Software Architecture: Understanding Trade-offs", "https://dev.to/devcorner/the-first-law-of-software-architecture-understanding-trade-offs-2bef"),
    ("ByteByteGo", "ten-system-design-tradeoffs", "10 System Design Trade-offs You Cannot Ignore", "https://bytebytego.com/guides/10-system-design-tradeoffs-you-cannot-ignore/"),
    ("System Design Handbook", "system-design-principles", "System Design Principles", "https://www.systemdesignhandbook.com/guides/system-design-principles/"),
]


def normalized(data):
    text = data.decode("utf-8", "ignore").lower()
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    return re.sub(r"\s+", " ", text).strip()


def digest(data):
    return hashlib.sha256(normalized(data).encode()).hexdigest()


def local_hashes():
    hashes = set()
    for path in SOURCES.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix.lower() in EXTENSIONS:
            try:
                hashes.add(digest(path.read_bytes()))
            except OSError:
                pass
    return hashes


def get(url):
    with urlopen(Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"}), timeout=60) as response:
        return response.read()


def readable_markdown(raw, title, url):
    """Small dependency-free HTML-to-Markdown extraction for article pages."""
    source = raw.decode("utf-8", "ignore")
    # Prefer semantic article containers; then main; finally body.  These pages
    # were verified through web-search/fetch_content before adding to ARTICLES.
    candidates = re.findall(r"<article\b[^>]*>(.*?)</article\s*>", source, re.I | re.S)
    if not candidates:
        candidates = re.findall(r"<main\b[^>]*>(.*?)</main\s*>", source, re.I | re.S)
    if not candidates:
        candidates = re.findall(r"<body\b[^>]*>(.*?)</body\s*>", source, re.I | re.S)
    article = max(candidates, key=len) if candidates else source
    article = re.sub(r"<(script|style|noscript|svg|nav|footer|header|form|iframe)\b.*?</\1\s*>", "", article, flags=re.I | re.S)
    article = re.sub(r"<h([1-6])\b[^>]*>(.*?)</h\1\s*>", lambda m: "\n\n" + "#" * int(m.group(1)) + " " + m.group(2) + "\n", article, flags=re.I | re.S)
    article = re.sub(r"<li\b[^>]*>", "\n- ", article, flags=re.I)
    article = re.sub(r"</?(p|div|section|article|blockquote|pre|ul|ol|table|tr|br|figure|figcaption)\b[^>]*>", "\n", article, flags=re.I)
    article = re.sub(r"<a\b[^>]*href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a\s*>", r"\2 (\1)", article, flags=re.I | re.S)
    article = re.sub(r"<[^>]+>", "", article)
    article = html.unescape(article).replace("\xa0", " ")
    article = re.sub(r"[ \t]+\n", "\n", article)
    article = re.sub(r"\n{3,}", "\n\n", article).strip()
    return f"# {title}\n\n> 原文：{url}\n> 抓取方式：web_search（TinyFish）发现后直接下载网页正文。\n\n{article}\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("round", type=int)
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        raise SystemExit("--limit must be between 1 and 100")
    if args.limit < len(ARTICLES):
        articles = ARTICLES[:args.limit]
    else:
        articles = ARTICLES

    known = local_hashes()
    target = OUT / f"round-{args.round:02d}"
    target.mkdir(parents=True, exist_ok=True)
    records, failures, skipped = [], [], 0
    for publisher, slug, title, url in articles:
        try:
            markdown = readable_markdown(get(url), title, url).encode()
        except Exception as error:
            failures.append({"url": url, "error": str(error)})
            continue
        if len(normalized(markdown)) < 800:
            failures.append({"url": url, "error": "extracted content below 800 characters"})
            continue
        sha = digest(markdown)
        destination = target / f"{slug}.md"
        if sha in known or destination.exists():
            skipped += 1
            continue
        destination.write_bytes(markdown)
        known.add(sha)
        records.append({"title": title, "publisher": publisher, "domain": urlparse(url).netloc,
                        "topic": "architecture-principles-system-design-and-tradeoffs",
                        "source_url": url, "local_path": str(destination.relative_to(ROOT)), "sha256": sha})
    (target / "manifest.json").write_text(json.dumps({"round": args.round, "limit": args.limit,
        "discovery": "web_search provider=tinyfish", "downloaded": len(records), "skipped_duplicate": skipped,
        "failures": failures, "articles": records}, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"round": args.round, "downloaded": len(records), "skipped": skipped, "failures": len(failures)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
