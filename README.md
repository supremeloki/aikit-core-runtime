# aikit-core-runtime

Runtime primitives: layered config, retries, backoff, discovery, queues, events, caches, scheduling and release orchestration.

20 packages, one repository, one CI, one license. Every package keeps its own `src/` layout, its own tests and its own `pyproject.toml`, so any of them still installs and runs on its own. Importing them side by side is the first step: shared helpers and a common release come next.

Why one repo instead of 20: a dozen separate repositories of one module each gave no shared tests, no CI and no release. Side by side, the suite runs in one job and a change in one package can be tested against the rest.

## Packages

| Package | What it does | Python LOC | Tests |
|---|---|---:|---|
| [`async-event-bus`](packages/async-event-bus) | An asyncio-native event bus: typed subscriptions with priorities, middleware chains, retry support, and publish history — decouple your components wit | 265 | pass |
| [`cache-abstraction-layer`](packages/cache-abstraction-layer) | A tiered caching abstraction with pluggable backends, TTL entries, LRU eviction, hit-ratio stats, and a decorator API — swap Redis for memory without  | 342 | pass |
| [`config-loader`](packages/config-loader) | Layered configuration loading: JSON + .env files merged in order, dotted-path access, `${VAR:-default}` environment references, and strictly typed acc | 316 | pass |
| [`config-migrator`](packages/config-migrator) | Versioned config migration with a registered step chain, composable transforms, optional rollback inverses, and automatic `schema_version` stamping —  | 347 | pass |
| [`config-validator`](packages/config-validator) | Validate JSON configuration files against declarative rules, deep-merge layered configs, and scan for accidentally-committed secrets — before they rea | 299 | pass |
| [`cron-scheduler-lite`](packages/cron-scheduler-lite) | A minimal in-process job scheduler: interval-based jobs with run budgets, failure isolation, lateness measurement, and full run history — cron semanti | 371 | pass |
| [`deployment-manager`](packages/deployment-manager) | A release orchestration manager: multi-environment promotion with health-check gates, approval workflows, automatic supersession of previous releases, | 298 | pass |
| [`distributed-cache-engine`](packages/distributed-cache-engine) | A distributed in-memory cache: consistent-hash routing across nodes, configurable replication, TTL expiry with per-node capacity eviction, and cluster | 295 | pass |
| [`docker-ai-runtime`](packages/docker-ai-runtime) | A containerized AI runtime layer: declarative container specs, Dockerfile/compose generation, and a dual client — real Docker CLI when present, determ | 355 | pass |
| [`event-driven-framework`](packages/event-driven-framework) | An event-driven architecture kit: pub/sub bus with dead-letter collection, saga orchestration with automatic compensation, and replayable event logs w | 326 | pass |
| [`feature-store-lite`](packages/feature-store-lite) | A minimal feature store: typed feature definitions, entity-keyed materialization with TTL freshness, on-demand transformers, and online vector assembl | 271 | pass |
| [`hardware-profiler`](packages/hardware-profiler) | Detects the machine it runs on — CPU, RAM, GPUs, disks — classifies it into a hardware tier, and answers the practical question: *what can this box ac | 410 | pass |
| [`health-check-probe`](packages/health-check-probe) | Health check registry for services: pluggable checks, three-state outcomes (healthy / degraded / unhealthy), slow-response flagging, exception capture | 304 | pass |
| [`message-broker-lite`](packages/message-broker-lite) | A lightweight message broker with queue semantics: FIFO delivery, visibility timeouts, exponential redelivery backoff, and dead-letter routing — SQS p | 300 | pass |
| [`pipeline-patterns`](packages/pipeline-patterns) | Compose processing steps into typed pipelines with retry, fallback, abort, and a full execution trace — so data flow reads top-to-bottom instead of hi | 269 | pass |
| [`pydantic-contracts`](packages/pydantic-contracts) | Declarative data contracts that return every violation at once — types, ranges, lengths, patterns, choices — with frozen results and a strict mode tha | 258 | pass |
| [`python-cli-framework`](packages/python-cli-framework) | A tiny declarative CLI layer: register commands as plain dataclasses and get flag parsing, choices validation, aliases, `--help`, `--version`, and con | 271 | pass |
| [`rate-limit-backoff`](packages/rate-limit-backoff) | Retry and rate limiting primitives for LLM APIs: four backoff strategies with jitter, a retry executor that distinguishes transient from fatal failure | 383 | pass |
| [`retry-policy-engine`](packages/retry-policy-engine) | Declarative retry policies with exponential backoff, jitter, exception classification, and a full attempt trace — because "just retry it" is how 3 a.m | 306 | pass |
| [`workflow-engine`](packages/workflow-engine) | A DAG workflow engine: tasks with dependencies, retry policies, automatic skipping of downstream work on failure, and context-based output flow — Airf | 322 | pass |

## Run everything

```bash
make test
```

## Run one package

```bash
PYTHONPATH=packages/<name>/src python -m pytest -q packages/<name>/tests
```

## Layout

```
packages/<name>/
  pyproject.toml
  README.md
  src/<package>/
  tests/
```

Local suite at merge time: 20 of 20 packages passing on Python 3.15, Windows.

Every package is dependency-light on purpose: the standard library carries most of it, and `duckdb` is the only heavier one.

## License

MIT, see [LICENSE](LICENSE).
