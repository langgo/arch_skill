# 直播间弹幕 Edge Gateway 架构设计

> 本文是《直播间弹幕系统架构设计》的子设计，聚焦 **Edge Gateway（边缘接入网关）**。它负责海量客户端长连接的接入、鉴权、订阅、本地扇出、背压保护与可恢复连接，而不承担弹幕的权威存储、审核决策或全局业务排序。

---

## 1. Executive summary

弹幕 Edge Gateway 是客户端与实时消息平台之间的连接层。其首要目标不是“转发 WebSocket 数据”，而是在高连接数、热点房间、高频推送、弱网重连和恶意流量并存时，稳定地提供一个受控的实时入口与出口。

推荐设计：

1. **Gateway 无持久业务状态、连接有局部状态**：网关本地保存连接、会话和订阅映射；权威业务状态仍属于身份、房间、弹幕接入和审核等领域服务。
2. **连接、会话、订阅三层分离**：一条物理连接可恢复会话；一个会话可订阅多个逻辑频道；房间到网关的订阅索引用于扇出，而不是维护全量“房间到用户”中心化映射。
3. **上行与下行严格隔离**：上行命令走鉴权、校验、限流和后端 RPC；下行消息进入按优先级划分的有界队列，慢客户端优先丢低优先级消息，而不是拖垮网关。
4. **以房间为扇出聚合单元**：Fanout Router 只向订阅了该房间的网关实例投递一次；网关在本机向多个连接完成最后一跳复制。
5. **明确投递语义**：网关到客户端默认是“尽力实时推送 + 有限窗口恢复”，不是端到端 exactly-once；客户端按 `messageId`、`roomEpoch`、`visibleSequence` 去重与排序。
6. **热点独立治理**：热点房间使用专门资源池、预热订阅、优先级队列和展示流限频，避免普通房间受连带影响。

---

# 2. Scope、边界与假设

## 2.1 网关负责什么

| 能力 | Gateway 职责 |
|---|---|
| 连接生命周期 | WebSocket 建连、心跳、空闲连接回收、优雅关闭、重连引导 |
| 身份接入 | Token 初验、会话建立、令牌刷新协同 |
| 连接级安全 | Origin 校验、协议校验、消息大小限制、DDoS/WAF 协同 |
| 上行命令 | 协议解码、基础校验、连接级/用户级限流、转发 |
| 下行推送 | 房间订阅、本地连接复制、批量编码、发送队列、背压 |
| 可靠恢复 | 记录客户端游标、断线提示、有限窗口补偿请求 |
| 流量治理 | 热点路由、慢客户端处理、限频、优先级与降级 |
| 可观测性 | 连接、队列、延迟、错误、带宽、消息生命周期指标 |

## 2.2 网关不负责什么

- 不作为弹幕内容的权威存储；
- 不决定内容审核结果；
- 不维护房间内的权威展示序列；
- 不处理支付、礼物、主播权限等复杂业务事务；
- 不依赖本地内存作为唯一可恢复状态；
- 不保证客户端一定收到每一条低优先级弹幕。

## 2.3 架构假设

| 维度 | 初始假设，需压测校准 |
|---|---|
| 全站峰值连接 | 200 万 |
| 单网关安全连接数 | 2 万～10 万，取决于协议、内存和 NIC |
| 单连接正常心跳 | 20～60 秒 |
| 普通用户下行展示流 | 5～20 条/秒 |
| 热点房间下行流 | 经过选流后的 5～10 条/秒 |
| 单条下行事件 | 0.5～1 KB，优先二进制编码 |
| 重连恢复窗口 | 30～120 秒 |
| 网关故障恢复目标 | 10 秒内重新建连并恢复订阅 |

这些是规划输入，不是容量承诺。单实例能力必须用真实 TLS、压缩、鉴权、下游订阅、网络抖动和慢客户端的压测数据校准。

---

# 3. Architecture drivers：驱动因素与质量场景

## 3.1 功能需求

1. 支持客户端建立、鉴权、刷新和关闭 WebSocket 连接。
2. 支持加入/离开直播间，建立房间订阅关系。
3. 支持上行发送弹幕、ACK、订阅、心跳、补偿请求等协议命令。
4. 支持接收 Fanout Router 下发的房间可见弹幕和控制事件。
5. 支持断线后根据游标恢复有限时间窗口内的关键消息。
6. 支持主播公告、撤回、禁言、房间关闭等控制类消息的高优先级下发。

## 3.2 非功能需求与优先级

| 优先级 | 属性 | 可度量目标示例 |
|---:|---|---|
| P0 | 可用性与隔离 | 单网关或单 AZ 故障不影响其他实例；连接可重建 |
| P0 | 资源保护 | 单个慢客户端、热点房间或攻击流量不能耗尽实例资源 |
| P0 | 安全 | 未鉴权、超额、非法协议或伪造身份无法进入业务链路 |
| P1 | 低延迟 | 网关转发与本地扇出不应显著侵蚀端到端 500 ms 预算 |
| P1 | 可恢复性 | 临时断线后可从游标恢复关键窗口内的事件 |
| P1 | 可观测性 | 每条命令和关键推送可关联 trace、房间、网关和序列 |
| P2 | 成本 | 连接数、出网、CPU、内存和日志成本可按房间/地域归因 |

## 3.3 质量属性场景

| 场景 | 刺激 | 网关响应 | 验收标准 |
|---|---|---|---|
| 热点突发 | 一个房间在 1 分钟内新增 20 万观众 | 动态扩充热点池，维护房间到网关的增量订阅 | 普通房间 p99 与错误率不恶化 |
| 慢客户端 | 某连接连续无法消费下行流 | 有界队列先丢普通消息，保留控制消息，随后断开 | 实例内存稳定，无全局队头阻塞 |
| 网关下线 | Pod/进程被终止 | 停止新建连，通知重连，连接迁移到健康实例 | 优雅关闭窗口内不再接收新订阅 |
| 扇出上游抖动 | Fanout Router 重复或乱序投递 | 按 `messageId` 去重、按序列转发或让客户端补偿 | 不因重复造成弹幕风暴 |
| 攻击流量 | 某 IP 高频建连、发包或发送大包 | 边缘限流、WAF、连接配额、协议断连 | 合法用户服务不受明显影响 |
| Redis 不可用 | 非权威会话缓存短暂不可用 | 已连接用户继续服务；新连接降级或回源校验 | 不将缓存故障放大为连接雪崩 |

---

# 4. 架构视图

## 4.1 系统上下文

```mermaid
flowchart LR
    C[Web or Mobile Client] -->|WebSocket over TLS| LB[Global Traffic and Load Balancer]
    LB --> G[Edge Gateway Pool]
    G -->|token validation| ID[Identity and Session Service]
    G -->|upstream commands| IN[Danmaku Ingress]
    G -->|subscribe and unsubscribe| FS[Fanout Subscription Service]
    FR[Fanout Router] -->|room events| G
    G -->|replay request| RP[Replay Service]
    G -->|metrics logs traces| OB[Observability Platform]
    G -->|edge rules and DDoS controls| SEC[WAF and Rate Limit]
```

> Mermaid 语法已校验。

### 信任边界

- **客户端到网关**：不可信网络边界；所有身份、消息大小、频率和协议字段均需校验。
- **网关到身份服务**：服务内网边界；只交换最少身份声明与令牌状态。
- **网关到弹幕接入服务**：命令边界；必须携带经网关确认的主体身份、连接元数据和关联 ID。
- **Fanout Router 到网关**：内部推送边界；必须鉴权、签名或 mTLS，防止伪造房间广播。
- **网关到可观测平台**：数据外发边界；禁止记录原始敏感内容和完整令牌。

## 4.2 容器与组件视图

```mermaid
flowchart TB
    subgraph GW[One Edge Gateway Instance]
        AC[Acceptor and TLS]
        PC[Protocol Codec]
        CM[Connection Manager]
        SM[Session Manager]
        RL[Admission and Rate Limiter]
        UH[Upstream Command Handler]
        SH[Subscription Handler]
        BH[Broadcast Handler]
        SQ[Per Connection Send Queues]
        WR[Writer Workers]
        LC[Local Connection and Room Index]
        HM[Health and Drain Manager]
    end

    AC --> PC --> CM
    CM --> SM
    PC --> RL
    RL --> UH
    RL --> SH
    SH --> LC
    BH --> LC
    LC --> SQ --> WR
    CM --> HM
    UH --> IN[Danmaku Ingress]
    SH --> FS[Subscription Service]
    FR[Fanout Router] --> BH
    SM --> ID[Identity Service]
```

> Mermaid 语法已校验。

### 组件职责

| 组件 | 职责 | 状态性质 |
|---|---|---|
| Acceptor and TLS | TCP/WebSocket 接入、TLS 卸载或透传、连接前粗粒度防护 | 短暂 |
| Protocol Codec | 帧解码、压缩解压、版本协商、大小校验 | 无状态 |
| Connection Manager | 连接注册、心跳、关闭、空闲超时、读写生命周期 | 本地易失 |
| Session Manager | 令牌声明、会话恢复票据、身份刷新协调 | 本地缓存 + 外部权威 |
| Admission and Rate Limiter | 鉴权、房间权限、配额、速率和负载准入 | 本地令牌桶 + 分布式策略 |
| Upstream Command Handler | 转发发送弹幕、ACK、控制命令并处理响应 | 无持久状态 |
| Subscription Handler | 加入/离开房间、订阅聚合、恢复订阅 | 本地易失 + 订阅服务 |
| Broadcast Handler | 接收房间事件、过滤目标、批量扇出、去重 | 本地短期缓存 |
| Per Connection Send Queues | 优先级队列、背压、丢弃与断连决策 | 本地易失、有界 |
| Health and Drain Manager | 就绪、存活、优雅下线、流量迁移 | 本地状态 |

---

# 5. 连接、会话与订阅模型

## 5.1 三层模型

### 物理连接 Connection

物理连接是一个 WebSocket/TLS 通道，包含：

```text
connectionId
socket metadata
remote IP and network tags
createdAt and lastHeartbeatAt
sendQueue state
gatewayInstanceId
```

连接随网络中断而失效，不是业务身份。

### 逻辑会话 Session

会话代表某用户设备在短时间内的可恢复身份状态：

```text
sessionId
userId
deviceId hash
auth claims and expiry
reconnect ticket
lastSeen cursor per room
risk tier
```

会话票据必须加密签名，并设置短 TTL。票据不能直接授予比原 Token 更高的权限；重连后仍须进行 Token 复核或安全的刷新流程。

### 房间订阅 Subscription

订阅表示一个会话希望接收某房间的某些逻辑通道：

```text
roomSessionId
channel: NORMAL | PRIORITY | CONTROL | CREATOR
filter profile
lastAcked cursor
subscription version
```

一条连接可能订阅多个频道；同一用户多个设备也可能各自订阅。网关应在本机做订阅去重和聚合。

## 5.2 本地索引

网关实例维护以下易失索引：

```text
connectionId -> ConnectionContext
sessionId -> connectionId set
roomSessionId -> LocalSubscriptionSet
roomSessionId + channel -> local connection set
messageId -> short lived de-dup cache
```

这些索引用于低延迟本地扇出，**不可作为唯一事实来源**。网关重启后，客户端重连或系统重建订阅即可恢复。

## 5.3 房间到网关的订阅聚合

Fanout Router 只需知道：

```text
roomSessionId -> {gateway A, gateway C, gateway F}
```

而不需要知道该房间全部几十万用户的连接详情。

订阅服务的更新应是边沿触发的：

- 本网关上某房间第一个本地订阅出现时，发送 `SUBSCRIBE(room, channel, gatewayId)`；
- 最后一个本地订阅离开时，发送 `UNSUBSCRIBE(...)`；
- 中间连接数量变化仅更新本地索引，不产生频繁的跨服务调用；
- 定期发送租约续期或心跳，避免网关异常退出留下僵尸订阅。

这样可以把上游订阅状态规模从“用户连接数”收敛为“网关-房间关系数”。

---

# 6. 上行命令路径

## 6.1 协议消息分类

| 类型 | 示例 | 处理优先级 | 是否进入业务后端 |
|---|---|---:|---|
| 连接控制 | HELLO、PING、PONG、CLOSE | P0 | 通常不进入 |
| 会话控制 | AUTH、REFRESH_TOKEN、RESUME | P0 | 身份服务 |
| 订阅控制 | JOIN_ROOM、LEAVE_ROOM、ACK_CURSOR | P0 | 订阅/回放服务 |
| 用户命令 | SEND_DANMAKU | P1 | 弹幕接入服务 |
| 管理命令 | MUTE、RECALL、PIN | P1 | 权限与治理服务 |
| 非关键互动 | 点赞、轻量互动 | P2 | 可异步或采样 |

## 6.2 上行链路处理顺序

1. **连接保护**：检查帧大小、压缩比、协议版本、非法 opcode 和单位时间帧数。
2. **身份解析**：从连接上下文提取已验证身份；不接受客户端自报 `userId`。
3. **命令授权**：校验用户是否可进入房间、是否可发送、是否被禁言。
4. **局部限流**：按连接、账号、设备、IP、房间执行快速令牌桶。
5. **全局/风险策略**：需要时查询策略缓存或调用准入服务。
6. **规范化**：生成或校验 `clientMsgId`、`traceId`、协议版本和内容长度。
7. **转发**：调用 Danmaku Ingress；设置短超时、无盲目重试。
8. **响应映射**：将业务响应转换为稳定客户端错误码。

### 上行发送语义

`SEND_DANMAKU` 到达网关不代表消息被接受。客户端收到以下之一才可确定状态：

- `RECEIVED_DURABLY`：Ingress 已确认原始事件持久进入 `Live Room Log`；
- `PENDING_REVIEW`：已受理，等待审核；
- `REJECTED`：被权限、频控或内容规则拒绝；
- `UNKNOWN`：网关与后端超时，客户端必须携带原 `clientMsgId` 查询或重试。

网关在遇到业务超时时，不能自动换一个幂等键重发命令；否则会制造重复弹幕。

### 与主设计对齐的消息生命周期约束

Gateway 只透传和执行权威状态，不自行创造业务终态：

```text
RECEIVED_DURABLY -> VISIBLE -> REVOKED
RECEIVED_DURABLY -> PENDING_REVIEW -> VISIBLE -> REVOKED
RECEIVED_DURABLY -> REJECTED
PENDING_REVIEW   -> REJECTED
VISIBLE          -> EXPIRED
```

约束：

- Gateway 看到 `RECEIVED_DURABLY` 仅表示“已持久受理”，不能本地推断为其他用户已可见；
- 只有带 `(roomSessionId, roomEpoch, visibleSequence)` 的 `VISIBLE` 事件才能进入普通展示队列；
- `REVOKED`、`MUTED`、`ROOM_CLOSED` 等控制事件属于 P0，下行不能被普通弹幕覆盖；
- `UNKNOWN` 不是业务终态，客户端必须查询或以原 `clientMsgId` 重试。

---

# 7. 下行扇出、背压与慢客户端

## 7.1 下行事件分类

| 优先级 | 消息类型 | 丢弃策略 |
|---:|---|---|
| P0 | 封禁、撤回、房间关闭、会话失效、重连指令 | 不应主动丢弃；失败则断连并恢复 |
| P1 | 主播消息、系统公告、付费/高价值互动 | 队列受压时优先保留 |
| P2 | 普通可见弹幕 | 可采样、合并、丢弃旧消息 |
| P3 | 在线人数、热度、调试统计 | 允许合并、覆盖或降频 |

## 7.2 每连接有界队列

建议每个连接使用逻辑优先级队列，而不是一个无限 FIFO：

```text
controlQueue:     very small, must-deliver intent
priorityQueue:    bounded
normalQueue:      bounded and lossy
coalescingQueue:  latest-value-wins
```

队列的上限既要限制**条数**，也要限制**字节数**。原因是表情、贴纸、富文本或压缩炸弹会导致“条数不多但内存巨大”。

### 背压策略

当下行积压上升时：

1. 首先合并 P3 状态类消息；
2. 再降低 P2 普通弹幕的展示密度；
3. 丢弃超过时效窗口的 P2 旧消息；
4. 保留 P0/P1，必要时拒绝新的低优先级订阅；
5. 若连接持续慢消费，发送 `SLOW_CONSUMER` 提示并主动关闭；
6. 客户端重连后通过游标恢复关键窗口，而不是要求网关永久缓存。

## 7.3 房间本地扇出算法

收到 Fanout Router 的 `(roomSessionId, channel, event)` 后：

1. 查询 `roomSessionId + channel -> LocalSubscriptionSet`；
2. 根据连接能力、用户偏好、区域策略做最后一层过滤；
3. 对同版本协议、同语言、同展示模板的连接批量序列化；
4. 将编码后的共享只读 buffer 引用写入多个连接队列；
5. Writer Worker 按连接可写事件和队列优先级进行发送；
6. 记录房间、网关、事件优先级和丢弃原因指标。

避免为每个连接重新 JSON 序列化同一条消息。高频房间应优先使用二进制协议或预编码消息模板，以减少 CPU 与 GC 压力。

## 7.4 客户端确认与有限恢复

客户端对“已渲染/已处理”的事件可批量发送：

```json
{
  "type": "ACK_CURSOR",
  "roomSessionId": "rs_123",
  "roomEpoch": 4,
  "visibleSequence": 928381
}
```

ACK 的用途是帮助恢复，而不是让网关永久保留所有历史。恢复流程：

1. 客户端带上最后确认游标重新订阅；
2. Gateway 校验游标格式与恢复窗口；
3. Gateway 或 Replay Service 查询短期事件日志；
4. 返回缺失窗口、快照或 `RESYNC_REQUIRED`；
5. 客户端按 `messageId` 和序列去重后渲染。

对于普通弹幕，产品可规定恢复窗口外不补；对于 P0 控制事件，需通过状态快照确保最终状态正确。

恢复与排序以 `(roomSessionId, roomEpoch, visibleSequence)` 为准：Gateway 不负责生成或改写这些字段，只负责透传、按序发送，并在 epoch 变化或窗口失效时返回 `RESYNC_REQUIRED`。

---

# 8. 热点房间架构

## 8.1 为什么热点不能只靠自动扩容

自动扩容有检测、调度、拉镜像、初始化、预热和负载迁移时间。若热点在几十秒内爆发，扩容通常赶不上瞬时压力。

因此热点房间必须具备预防性机制：

- 活动预告驱动的容量预热；
- 房间等级与独享网关池；
- 网关按房间/频道维度的出站预算；
- 普通展示流限频与抽样；
- 高优先级消息单独通道；
- 房间接入限流与用户侧发送冷却；
- 实时监测房间的网关数、出站带宽、发送队列与消息丢弃率。

## 8.2 热点分片与路由

网关应以连接均衡为主，而不是要求同一房间的用户落在同一实例。一个房间的连接可以分布在很多网关上：

```text
hot room -> gateway pool shards -> local client connections
```

Fanout Router 通过“房间订阅网关集合”实现多实例投递。热点房间可以：

- 绑定热点专用网关池；
- 按地域、协议版本或用户等级拆分下行频道；
- 对普通消息做每秒预算，如每连接最多 8 条/秒；
- 将高优先级控制消息复制到全部相关网关；
- 在极端情况下停止接收低价值互动，但保留看播和核心控制能力。

## 8.3 发送与观看的资源隔离

观看连接主要消耗下行带宽和 socket；发送弹幕主要消耗上行 CPU、审核和日志写入。两类压力不能混在同一个无隔离资源池中。

建议：

- 网关线程池/事件循环区分 read、decode、write；
- 上行命令设置独立并发预算；
- 热点扇出使用独立 worker 与出站带宽预算；
- 审核、接入和回放调用采用独立连接池与熔断器；
- 非关键统计不与 P0 控制消息共享队列。

---

# 9. 高可用、故障恢复与发布

## 9.1 可用性拓扑

默认推荐单地域多可用区部署：

- 负载均衡将连接均匀分配到多个 AZ；
- 每 AZ 至少保有可承载失去一个实例后的连接余量；
- 关键依赖（身份、订阅、回放、扇出接入）均有跨 AZ 可用能力；
- 单个房间的网关订阅集合自然跨多个实例和 AZ；
- 跨地域需求出现时，采用“房间主地域写入 + 本地接入边缘转发或异步复制”的演进方式，不直接承诺多主排序。

## 9.2 网关故障行为

网关实例不可恢复时，连接会中断；正确策略不是尝试迁移 TCP/WebSocket 连接，而是：

1. 健康检查将实例摘流；
2. 客户端使用退避和抖动重新建连；
3. 客户端携带恢复票据和房间游标；
4. 新网关重新完成鉴权和订阅；
5. 对可恢复消息做有限回放；
6. 对房间状态、禁言等控制状态下发快照。

## 9.3 优雅下线

发布、扩缩容或节点维护时：

1. 标记实例为 `draining`，停止接受新连接；
2. 停止接收新的低优先级房间订阅；
3. 向现有连接发送带随机延迟的 `RECONNECT_HINT`；
4. 保留 P0 控制下行直至截止时间；
5. 等待活跃连接自然迁移或到达最大 drain 时长；
6. 记录未完成连接数后强制关闭；
7. 由客户端恢复协议补齐。

必须避免同一批实例同时下线，否则会制造重连风暴。

## 9.4 发布策略

- 金丝雀：先灰度少量网关、少量地域、少量协议版本；
- 指标门禁：建连成功率、p99 建连时间、写队列长度、出站丢弃率、CPU、FD、GC、重连率；
- 快速回滚：新连接切回旧版本，已连接实例继续 drain；
- 兼容性：协议字段只做向后兼容的增量扩展；删除字段必须先完成客户端版本观测与过期治理。

---

# 10. Security design

## 10.1 威胁与控制

| 威胁 | 示例 | 控制措施 |
|---|---|---|
| 未授权订阅 | 用户伪造房间或付费频道订阅 | Token 中的主体声明 + 房间资源授权 |
| 身份伪造 | 客户端自传 userId/VIP 身份 | 身份只来自验证后的 Token/服务端声明 |
| 协议攻击 | 超大帧、压缩炸弹、畸形 JSON | 最大帧/解压后大小、解析深度和速率限制 |
| 连接耗尽 | 高速建连、不发心跳、半开连接 | WAF、IP 配额、TLS 保护、心跳和空闲回收 |
| 弹幕刷屏 | 自动脚本高频发送 | 多维令牌桶、设备风险、内容指纹、处罚联动 |
| 内部伪造广播 | 非法服务向网关推送房间消息 | mTLS、服务身份、消息签名/授权主题 |
| 敏感信息泄漏 | 日志记录 Token、原文、IP | 脱敏日志、令牌禁止记录、最小化字段 |
| 重放攻击 | 重放旧的 SEND 或订阅消息 | 短期 Token、nonce、clientMsgId、服务端幂等 |

## 10.2 Token 与会话策略

- Access Token 使用短 TTL；
- WebSocket 建连阶段完成认证，Token 即将过期时服务端发起刷新提示；
- Token 过期后禁止新的上行写命令，可为有限时间内下行观看设置产品允许的宽限期；
- 账号封禁、权限撤销等高风险变化应通过控制通道主动推送，而不是等待 Token 自然过期；
- 会话恢复票据只绑定用户、设备、协议版本和短期游标，不能取代正式身份凭据。

---

# 11. Observability、容量与成本

## 11.1 核心指标

### 连接层

```text
active_connections
connection_accept_rate
connection_reject_rate
handshake_latency_p99
auth_failure_rate
heartbeat_timeout_rate
reconnect_success_rate
connections_per_instance
file_descriptor_utilization
```

### 下行与背压

```text
outbound_bytes_per_second
messages_per_second_by_priority
send_queue_bytes_p99
send_queue_age_p99
dropped_messages_total_by_reason
slow_consumer_disconnects
write_latency_p99
```

### 房间与扇出

```text
subscribed_gateways_per_room
local_subscribers_per_room
fanout_event_lag
fanout_duplicate_drop_count
hot_room_bandwidth
room_level_admission_reject_rate
```

### 上行与依赖

```text
upstream_commands_per_second
command_latency_p99
upstream_timeout_rate
rate_limit_rejections_by_dimension
identity_cache_hit_rate
subscription_lease_failures
```

## 11.2 告警原则

只对可行动的问题告警。例如：

| 告警 | 条件示例 | 首要动作 |
|---|---|---|
| 网关连接饱和 | 连接数或 FD 使用率持续高于 80% | 扩容/摘除异常实例/限新连接 |
| 下行队列积压 | P99 队列年龄超过目标 | 排查慢客户端、下游流量或带宽 |
| 热点异常 | 单房间带宽和订阅网关数陡增 | 升级房间等级、启用热点策略 |
| 重连风暴 | 重连率突然上升 | 检查发布、AZ、LB、证书和依赖 |
| 订阅租约异常 | 大量订阅续租失败 | 检查订阅服务，保护扇出链路 |
| 上行超时 | Ingress p99 或超时升高 | 熔断、限流、检查接入与日志系统 |

## 11.3 容量估算

连接数量不能只按内存估算。单网关容量至少受以下因素共同限制：

```text
safe_connections = min(
  file descriptor limit,
  memory budget / bytes per connection,
  event-loop CPU capacity,
  TLS and protocol CPU capacity,
  NIC bandwidth / expected outbound per connection,
  send queue headroom
)
```

按 Little 定律估算一个实例的下行在途工作：

```text
inflight writes = outbound event rate × average write completion time
```

例如，实例向本地连接下发 20 万条/秒、平均写完成时间为 20 ms，则平均存在约 4,000 个在途写操作。实际设计仍需预留突发、网络抖动和实例故障余量。

容量验收必须在以下条件下压测：

- 真实 TLS 与协议编码；
- 热点和普通房间混合流量；
- 连接中包含弱网、低速和频繁重连客户端；
- 真实或近似的消息体大小分布；
- 业务上行、订阅变化和下行扇出同时发生；
- 单实例、单 AZ 和依赖服务故障注入。

## 11.4 TCP、WebSocket 与 TLS 参数基线

> 本节给出**起始基线和压测项，不是通用生产定值**。实际参数受 Linux 内核版本、容器 cgroup 限制、负载均衡层、TLS 终止位置、客户端网络和消息体分布影响；必须先在与生产等价的环境完成基准与故障压测，再按实例规格、地域和房间等级固化配置。

### 11.4.1 TCP 连接参数与原则

| 参数/机制 | 建议起点 | 设计意图 | 必须验证的风险 |
|---|---|---|---|
| `SO_RCVBUF` / TCP 接收缓冲 | 由内核自动调优；网关不盲目设置很大固定值 | 上行弹幕包小且频率受限，避免空闲连接占用大量内核内存 | 高 RTT、突发上行时是否造成读取延迟或丢包重传 |
| `SO_SNDBUF` / TCP 发送缓冲 | 由内核自动调优，并与应用层队列总预算联合限制 | 不把慢客户端积压隐藏在内核发送缓冲中 | 发送缓冲过大导致每连接内存失控；过小导致吞吐下降 |
| `TCP_NODELAY` | 对低延迟控制/弹幕帧通常启用 | 避免小包被 Nagle 延迟；批量发送应在应用层完成 | 小包过多造成协议头和 syscall 开销上升 |
| keepalive | TCP keepalive 仅作半开连接兜底；业务 Ping/Pong 为主 | 更快发现移动网络切换、NAT 回收和死连接 | 过短间隔带来移动端耗电、服务端心跳风暴 |
| `TCP_USER_TIMEOUT` | 设置为业务可接受的写入无进展上限 | 对持续无法写出的连接及时释放资源 | 与客户端弱网容忍、重连策略和 LB 超时不一致 |
| listen/SYN backlog | 按压测后的峰值新建连率和重连风暴预留 | 防止发布、AZ 故障时半连接和排队耗尽 | 仅调大 backlog 而身份服务/TLS CPU 无容量会转移瓶颈 |
| 文件描述符 | 显式设置实例 `nofile` 与容器 FD 上限，并预留非 socket FD | 每个 TCP 连接通常至少占一个 FD | FD 达上限会造成新连接失败且恢复慢 |

TCP 缓冲区不是“免费缓存”。对任意连接，必须把内核和应用层积压放在同一内存账本中：

```text
per_connection_buffer_budget =
  effective_tcp_receive_buffer
+ effective_tcp_send_buffer
+ application_read_buffer
+ application_outbound_queue
```

其中 `effective_tcp_*_buffer` 是内核实际分配量，不应简单等同于配置上限；内核自动调优、cgroup 内存回收和网络 RTT 都会改变实际占用。容量评审必须通过 OS socket 内存指标和进程 RSS 共同校验。

### 11.4.2 WebSocket 协议与帧限制

| 项目 | 推荐基线 | 原因 |
|---|---|---|
| 传输 | `WSS`（WebSocket over TLS） | 防止令牌、弹幕和用户元数据在公网链路泄漏 |
| 最大单帧/单消息大小 | 文本弹幕建议 4～16 KiB；协议硬上限建议不超过 64 KiB | 弹幕不是文件传输；限制解析内存、恶意大包和 GC 压力 |
| 解压后上限 | 不低于压缩前限制，且必须设置绝对字节上限 | 防止压缩炸弹占用内存/CPU |
| 压缩扩展 | 默认关闭 `permessage-deflate`；只有实测证明省下的带宽大于 CPU 和安全成本时按客户端能力灰度开启 | 弹幕通常很短，压缩收益有限，且会增加 CPU、延迟与压缩炸弹风险 |
| Ping/Pong | 建议 20～60 秒；连续 2～3 个周期未响应再判死 | 用于业务级活性检测；具体值需与移动端耗电、NAT/LB 空闲超时对齐 |
| 空闲超时 | 以“业务 Ping/Pong + LB idle timeout + TCP keepalive”整体设计，且由最长到最短关系明确 | 避免 LB 先断、网关后知或心跳失效 |
| 每连接入站限制 | 按帧数、字节数和状态命令数三类令牌桶限制 | 防止小包洪泛、大包攻击与高频订阅切换 |
| 每连接出站限制 | 按优先级队列、消息数/秒、字节数/秒共同限制 | 保护慢客户端和实例 NIC，不把拥堵扩散到全局 |
| 批处理 | 在短时间窗内合并低优先级弹幕，并保留每条 `messageId` 与序列 | 降低 syscall、TLS record 和协议头开销，不破坏客户端去重 |

协议解析还应限制：最大嵌套深度、字段数量、字符串长度、无效帧比例、单位时间协议错误次数。达到阈值时，网关应记录脱敏安全事件并断开连接，而不是继续解析。

### 11.4.3 连接级资源账本

不能给出脱离运行时、内核和业务流量的“固定每连接内存/CPU”承诺。应按下列模型和三类连接分别估算：**空闲健康连接、正常活跃连接、慢消费连接**。

```text
per_connection_memory =
  kernel_tcp_control_and_effective_buffers
+ tls_session_and_crypto_state
+ websocket_parser_and_codec_state
+ connection_context_and_auth_claims
+ application_read_buffer
+ queued_outbound_bytes
+ timers_metrics_and_runtime_object_overhead
```

其中前六项的典型性质如下：

| 项 | 空闲健康连接 | 活跃连接 | 慢消费连接 | 管理要求 |
|---|---|---|---|---|
| 内核 TCP 控制块与缓冲 | 基线占用 | 随收发和 RTT 调整 | 发送侧可能扩大 | 采集 socket memory，而不是只看进程堆 |
| TLS/协议状态 | 基线占用 | 增加加解密工作集 | 通常不大幅增长 | 会话复用降低握手成本，不替代连接容量 |
| 网关连接上下文 | 基线占用 | 基本稳定 | 基本稳定 | 上下文只存最少声明，禁止持有完整用户资料 |
| 应用读缓冲 | 小且有上限 | 短时增加 | 应保持有界 | 解析完成及时归还/复用 buffer |
| 应用下行队列 | 应接近零 | 随短时突发波动 | 最大风险项 | 同时限制字节、消息数和队列年龄 |
| 观测/定时器对象 | 基线占用 | 基本稳定 | 基本稳定 | 高基数标签不得包含原始 userId/messageId |

建议为每个优先级队列先给出**预算分配**，再根据实例内存反推连接上限。例如，假设普通连接的应用层队列上限为 128 KiB，100,000 个连接在全部同时顶满时仅应用队列理论上界就是：

```text
100,000 × 128 KiB = 12.2 GiB
```

这还不包括内核发送缓冲、TLS、连接对象、读缓冲、运行时碎片和进程安全余量。因此不能把每连接 128 KiB 当成默认常态，也不能允许所有连接同时拿到该预算。推荐同时实施：

1. 每连接硬上限；
2. 每实例总下行队列字节上限；
3. 每房间总下行预算；
4. P0/P1/P2 优先级配额；
5. 连接持续慢消费时的降频、丢弃与断连阈值。

### 11.4.4 CPU 与带宽模型

空闲连接的 CPU 成本主要来自定时器、心跳和运行时调度；活跃连接的成本主要来自 TLS、协议编解码、压缩、复制、排队和写系统调用。因此 CPU 应采用“连接基线 + 每事件/每字节增量”模型：

```text
gateway_cpu =
  active_connections × heartbeat_and_timer_cost
+ new_connections_per_second × tls_handshake_and_auth_cost
+ ingress_messages_per_second × decode_validate_route_cost
+ egress_messages_per_second × encode_queue_write_cost
+ egress_bytes_per_second × tls_encrypt_copy_network_cost
+ compression_cost
```

下行扇出时，应对相同协议版本、语言、模板和权限视图的消息复用编码后的只读 buffer；连接队列保存引用或受控分片，而不是为每个连接重复 JSON 序列化。必须验证引用计数、buffer 生命周期和慢客户端队列不会导致共享 buffer 长时间无法释放。

带宽上限也要从单连接平均值反推：

```text
required_egress_bps =
  active_connections
× average_visible_messages_per_second
× average_wire_bytes_per_message
× protocol_and_tls_overhead_factor
```

平均值只能用于预算，热点房间和突发重连必须按 p95/p99 消息大小、短周期峰值和实例/AZ 故障后的剩余容量验证。

### 11.4.5 容量压测与配置固化方法

先在生产等价环境进行基准测试，再形成按机器规格、地域和房间等级管理的配置档案。至少输出以下实测值：

| 项目 | 必测数据 | 配置决策 |
|---|---|---|
| 空闲连接基线 | 每 1 万连接的 RSS、内核 socket memory、FD、心跳 CPU | 安全空闲连接上限 |
| 正常活跃连接 | 真实消息体、TLS、鉴权下的 CPU、p99 写延迟、出网 | 每实例活跃连接和带宽上限 |
| 慢客户端 | 限速、停读、丢包、RTT 抖动下的队列字节和断连率 | 队列字节/年龄阈值与丢弃策略 |
| 建连风暴 | 发布/AZ 故障后的 TLS 握手、认证、backlog、重连成功率 | 新建连限流、预热与 drain 配置 |
| 压缩开关 | 开/关压缩的 CPU、P99、出网、攻击面 | 是否按端/地域启用压缩 |
| 依赖异常 | 身份、订阅、Ingress、Fanout 抖动或超时 | 熔断、降级和拒绝新流量阈值 |

配置变更必须通过金丝雀。验收不只看“连接数达到目标”，还必须在 N+1 实例余量下满足：CPU、RSS、内核 socket memory、FD、GC 暂停、p99 发送延迟、队列年龄、丢弃率、重连成功率、NIC 使用率及业务端到端可见延迟。

## 11.5 成本归因

网关成本的主要驱动项：

```text
compute + memory + connection baseline
+ TLS CPU
+ network egress
+ load balancer connections
+ observability ingestion
+ hot-room reserved capacity
+ multi-AZ resilience headroom
```

建议按以下维度归因：地域、房间等级、主播/业务线、协议版本、消息优先级、出网带宽和连接时长。只看全站网关总成本无法指导热点治理和产品策略。

---

# 12. API、错误与兼容性约定

## 12.1 客户端错误码

| 错误码 | 含义 | 客户端建议 |
|---|---|---|
| `UNAUTHENTICATED` | 身份无效或过期 | 刷新 Token 后重连 |
| `FORBIDDEN` | 无房间/频道权限 | 停止重试，展示权限提示 |
| `RATE_LIMITED` | 触发频控 | 按服务端 `retryAfterMs` 等待 |
| `ROOM_UNAVAILABLE` | 房间关闭或不可用 | 退出订阅或刷新房间状态 |
| `BACKPRESSURE` | 网关或房间临时过载 | 退避后重试非关键操作 |
| `RESYNC_REQUIRED` | 恢复游标过旧或 epoch 不一致 | 获取快照后重新订阅 |
| `PROTOCOL_UNSUPPORTED` | 协议版本不支持 | 升级 SDK 或回退兼容版本 |

## 12.2 版本策略

- 协议使用 `version` 和 `type` 明确消息语义；
- 新字段必须可选，旧客户端可忽略；
- 枚举增加新值时，客户端必须安全降级；
- 不复用已废弃字段语义；
- 服务端记录客户端协议版本分布，达到淘汰门槛后才删除兼容路径；
- 对批量下行事件支持 frame 内多消息封装，但不得破坏单消息的独立去重标识。

---

# 13. ADRs、风险与验证计划

## 13.1 建议 ADR

- **GW-ADR-001：Gateway 仅保存可丢失的连接与订阅本地状态，不保存弹幕权威状态。**
- **GW-ADR-002：房间扇出采用“房间 → 网关集合 → 本地连接”的两级模型。**
- **GW-ADR-003：下行采用优先级有界队列；普通弹幕允许在慢客户端场景丢弃。**
- **GW-ADR-004：WebSocket 断线通过重连和游标回放恢复，不迁移底层连接。**
- **GW-ADR-005：热点房间允许独享网关池、下行预算和展示流限频。**
- **GW-ADR-006：Gateway 到客户端不承诺 exactly-once，采用消息 ID、序列与客户端去重。**

## 13.2 风险与处理

| 风险 | 严重度 | 缓解措施 |
|---|---:|---|
| 无限发送队列导致 OOM | P0 | 字节/消息数双上限、分优先级队列、慢客户端断连 |
| 单房间扇出放大导致全站带宽耗尽 | P0 | 房间等级、选流、出站预算、专用池 |
| 重连风暴击穿身份或订阅服务 | P0 | 客户端抖动退避、网关限新建连、缓存与批量恢复 |
| 网关本地状态被错误当作权威 | P0 | 明确易失状态边界、重连重建、租约机制 |
| 过度依赖中心化订阅表 | P1 | 订阅按网关聚合、边沿更新、租约清理 |
| 协议升级引发旧客户端断连 | P1 | 向后兼容、灰度、协议版本观测 |
| 日志/Trace 成本过高 | P2 | 采样、聚合指标、内容脱敏、热点特例预算 |

## 13.3 验证计划

| 假设 | 测试 | 通过阈值 | 失败后的决策 |
|---|---|---|---|
| 单实例连接容量可信 | 真实 TLS、心跳、混合下行负载压测 | CPU、内存、FD、p99 延迟均低于阈值 | 下调每实例目标并扩容/优化协议 |
| 慢客户端不会拖垮网关 | 注入低带宽与停读连接 | 队列有界、P0 消息优先、实例内存稳定 | 收紧队列和断连阈值 |
| 热点隔离有效 | 热点房间突发 + 普通房间基线压测 | 普通房间 SLO 不劣化 | 独立池/加强房间预算 |
| 故障后能恢复 | 杀实例、断订阅服务、模拟 AZ 故障 | 重连/补偿达到 RTO 目标 | 优化客户端恢复与依赖冗余 |
| 攻击防护有效 | 建连洪泛、超大帧、协议畸形测试 | 合法流量保持可用 | 前置 WAF/限流并加严解析限制 |
| 发布安全 | 金丝雀发布与版本回退演练 | 无明显重连率和队列异常 | 调整发布门禁与 drain 策略 |

---

# 14. 架构评审结论与上线门禁

```text
Decision: Conditionally approved
Scope reviewed: 弹幕实时接入 Edge Gateway
Overall maturity: guarded production
```

## P0 上线门禁

以下项必须在全量生产前提供证据：

1. 每连接下行队列具有条数与字节数上限，且完成慢客户端压测。
2. 网关故障、重启和优雅下线后的重连与订阅恢复已经演练。
3. 上行发送命令具备身份校验、限流、幂等键透传和超时未知语义。
4. 热点房间具备选流、资源隔离和带宽预算，且完成混合压测。
5. 所有内部推送通道具备服务认证与授权，不能伪造房间消息。
6. 建连、连接数、队列、下行丢弃、出网、重连、依赖超时等指标有看板、告警和 Runbook。
7. 协议兼容、灰度发布、回滚和实例 drain 流程已完成演练。
8. 客户端与网关联调验证了 `RECEIVED_DURABLY / PENDING_REVIEW / VISIBLE / REVOKED / REJECTED` 的权威生命周期、`UNKNOWN` 后基于原 `clientMsgId` 的查询/重试语义，以及 `RESYNC_REQUIRED` 与 `roomEpoch` 切换恢复语义。

## 下一步决策

1. 用真实客户端协议和目标地域网络条件确定单实例安全连接数。
2. 明确普通、主播、管理员、付费用户各自的消息恢复和丢弃语义。
3. 确定热点房间分级阈值、展示流预算与独享资源成本上限。
4. 明确身份服务、订阅服务、Replay Service 的依赖 SLO，并据此定义网关降级策略。
5. 制定客户端 SDK 的协议兼容周期、Token 刷新策略与断线恢复验收标准。
