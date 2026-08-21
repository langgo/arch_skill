# 本地架构设计文章库

本目录保存从公开互联网资料库下载的架构设计文章，主题包括系统设计面试、分布式系统、存储与索引、缓存、消息队列、网络协议、认证授权、负载均衡、交易支付、推荐搜索、可用性、一致性与可观测性。

- **已下载 Markdown/MDX/HTML/AsciiDoc 文档：3400 篇**。本次基于架构师 Skill 盘点出的缺口，新增 400 篇架构方法论、安全与成本治理资料。
- 本次通过 **web-search（TinyFish）** 检索架构设计方法、ADR/C4/arc42、DDD/EventStorming、威胁建模、零信任、软件供应链安全、FinOps、容量与性能工程、AI/LLM 安全等主题；搜索结果用于定位公开开源项目的原始技术文档。为保证正文可追溯、可重复下载并规避转载/失效页，正文均从这些项目的原始文档目录下载。
- 增量批次逐篇对规范化正文计算 SHA-256，并在写入前与整个本地语料库比对；当前保留 **3400 篇内容互不重复** 的文档。
- 新增方法论和治理来源包括 ADR 指南、arc42 模板与 C4/ADR 示例、EventStorming 速查、SLSA 软件供应链规范、FOCUS FinOps 成本数据规范，以及 OWASP Cheat Sheet Series（威胁建模、零信任、身份认证授权、多租户、隐私、微服务、云/Kubernetes、供应链、AI Agent、LLM/RAG 安全）。既有资料继续覆盖 NATS/IPFS、云工程、分布式 SQL、数据湖、实时分析、可观测性、服务网格、工作流、流量治理等架构核心主题。
- 来源保留原始目录、许可证与署名；再利用时请遵守每个仓库的许可条款。

## 来源与文档数

| 本地目录 | 来源仓库 | Markdown/MDX/HTML 数 |
|---|---|---:|
| `system-design-101` | https://github.com/ByteByteGoHq/system-design-101 | 418 |
| `dream-system-design-interviews` | https://github.com/DreamOfTheRedChamber/system-design-interviews | 278 |
| `puncsky-system-design` | https://github.com/puncsky/system-design-and-architecture | 99 |
| `david-system-design-notes` | https://github.com/david8zhang/system-design-notes | 84 |
| `codersguild-system-design` | https://github.com/codersguild/System-Design | 49 |
| `coding-interview-university` | https://github.com/jwasham/coding-interview-university | 33 |
| `liquidslr-system-design-notes` | https://github.com/liquidslr/system-design-notes | 29 |
| `admol-system-design` | https://github.com/Admol/SystemDesign | 28 |
| `system-design-primer` | https://github.com/donnemartin/system-design-primer | 23 |
| `web-search-rounds` | web-search 发现的 NATS、Traefik、Cilium、Temporal、Istio、OpenTelemetry、etcd、Envoy、RocketMQ、Pulsar、IPFS、CockroachDB、Iceberg、Druid、Loki、Jaeger、Zipkin、ADR、arc42、SLSA、FOCUS FinOps、OWASP 等公开原始文档 | 2354 |
| `algodeck` | https://github.com/teivah/algodeck | 9 |
| `interviewready-system-design-resources` | https://github.com/InterviewReady/system-design-resources | 7 |
| `karan-system-design` | https://github.com/karanpratapsingh/system-design | 6 |
| `awesome-system-design-resources` | https://github.com/ashishps1/awesome-system-design-resources | 1 |
| `checkcheckzz-system-design` | https://github.com/checkcheckzz/system-design-interview | 1 |
| `shashank-system-design` | https://github.com/shashank88/system_design | 1 |

## 快速查找

```bash
# 全文查找（例：幂等、缓存、支付、直播、限流）
rg -n -i 'idempotency|cache|payment|livestream|rate.?limit' sources/

# 浏览 ByteByteGo 系统设计专题（400 篇）
find sources/system-design-101/data/guides -name '*.md' | sort

# 浏览系统设计面试专题
find sources/dream-system-design-interviews -name '*.md' | sort

# 浏览按轮次保存的检索发现来源及其溯源清单
find sources/web-search-rounds -path '*/round-*/manifest.json' -print | sort
```

> 下载更新日期：2026-03-10。本文档仅提供集合索引；文章正文均保存在各来源目录内。
