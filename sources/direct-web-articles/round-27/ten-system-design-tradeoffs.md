# 10 System Design Trade-offs You Cannot Ignore

> 原文：https://bytebytego.com/guides/10-system-design-tradeoffs-you-cannot-ignore/
> 抓取方式：web_search（TinyFish）发现后直接下载网页正文。

Categories

Categories

API and Web Development (/guides/api-web-development/)Real World Case Studies (/guides/real-world-case-studies/)AI and Machine Learning (/guides/ai-machine-learning/)Database and Storage (/guides/database-and-storage/)Technical Interviews (/guides/technical-interviews/)Caching & Performance (/guides/caching-performance/)Payment and Fintech (/guides/payment-and-fintech/)Software Architecture (/guides/software-architecture/)DevTools & Productivity (/guides/devtools-productivity/)Software Development (/guides/software-development/)Cloud & Distributed Systems (/guides/cloud-distributed-systems/)How it Works? (/guides/how-it-works/)DevOps and CI/CD (/guides/devops-cicd/)Security (/guides/security/)Computer Fundamentals (/guides/computer-fundamentals/)

  System Design  Tradeoffs

#  10 System Design Tradeoffs You Cannot Ignore

 Explore 10 crucial system design tradeoffs for robust architecture.

 Share

Download

Edit on GitHub
 (https://github.com/ByteByteGoHq/system-design-101/blob/main/data/guides/10-system-design-tradeoffs-you-cannot-ignore.md)

If you don’t know trade-offs, you DON’T KNOW system design.

## 1. Vertical vs Horizontal Scaling

Vertical scaling is adding more resources (CPU, RAM) to an existing server.

Horizontal scaling means adding more servers to the pool.

## 2. SQL vs NoSQL

SQL databases organize data into tables of rows and columns.

NoSQL is ideal for applications that need a flexible schema.

## 3. Batch vs Stream Processing

Batch processing involves collecting data and processing it all at once. For example, daily billing processes.

Stream processing processes data in real time. For example, fraud detection processes.

## 4. Normalization vs Denormalization

Normalization splits data into related tables to ensure that each piece of information is stored only once.

Denormalization combines data into fewer tables for better query performance.

## 5. Consistency vs Availability

Consistency is the assurance of getting the most recent data every single time.

Availability is about ensuring that the system is always up and running, even if some parts are having problems.

## 6. Strong vs Eventual Consistency

Strong consistency is when data updates are immediately reflected.

Eventual consistency is when data updates are delayed before being available across nodes.

## 7. REST vs GraphQL

With REST endpoints, you gather data by accessing multiple endpoints.

With GraphQL, you get more efficient data fetching with specific queries but the design cost is higher.

## 8. Stateful vs Stateless

A stateful system remembers past interactions.

A stateless system does not keep track of past interactions.

## 9. Read-Through vs Write-Through Cache

A read-through cache loads data from the database in case of a cache miss.

A write-through cache simultaneously writes data updates to the cache and storage.

## 10. Sync vs Async Processing

In synchronous processing, tasks are performed one after another.

In asynchronous processing, tasks can run in the background. New tasks can be started without waiting for a new task.

##
Related Guides

  Software Architecture   (/guides/software-architecture/)

### Top 5 Software Architectural Patterns

Software Architecture (/guides/top-5-software-architectural-patterns/)

### Typical Microservice Architecture

Software Architecture (/guides/what-does-a-typical-microservice-architecture-look-like/)

### The Ultimate Software Architect Knowledge Map

Software Architecture (/guides/the-ultimate-software-architect-knowledge-map/)

### MVC, MVP, MVVM, VIPER Patterns

Software Architecture (/guides/mvc-mvp-mvvm-viper-patterns/)

### Linux Boot Process Explained

Software Architecture (/guides/linux-boot-process-explained/)

### How Do Computer Programs Run?

Software Architecture (/guides/how-do-computer-programs-run/)
