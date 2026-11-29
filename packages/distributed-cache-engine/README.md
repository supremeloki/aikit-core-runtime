# dist-cache

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A distributed in-memory cache: consistent-hash routing across nodes, configurable replication, TTL expiry with per-node capacity eviction, and cluster-wide invalidation — Redis concepts, pure Python.

## 🚀 Overview

`dist-cache` models the core of a cache cluster. A **consistent hash ring** (SHA-1, 64 virtual nodes per member) routes each key to its primary node while spreading load; **replication** writes the same key to N−1 additional owners so reads survive a primary miss; **TTL + capacity** bounds memory on every node independently; `invalidate()` clears replicas cluster-wide.

## ✨ Features

- **Consistent hashing:** stable ownership across lookups; virtual nodes smooth distribution
- **Replication factor:** writes fan out to `replicas` owners; fallback reads check them in order
- **Per-node isolation:** independent locks, hit/miss counters, eviction accounting
- **Lazy TTL expiry:** stale entries removed on access without background threads
- **Cluster-wide invalidate:** returns how many nodes actually held the key
- **Deterministic tests:** seeded ring positions, no sleeps required except explicit TTL test
- **Zero dependencies**

## 🚧 Structure

```
distributed-cache-engine/
├── src/dist_cache/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/distributed-cache-engine.git
cd distributed-cache-engine
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from dist_cache import CacheNode, DistributedCache

cluster = DistributedCache(
    [CacheNode("node-1"), CacheNode("node-2"), CacheNode("node-3")],
    replicas=2,
)
cluster.put("session:abc", {"user": "sara"}, ttl_seconds=600)
print(cluster.get("session:abc"))
print([s.__dict__ for s in cluster.cluster_stats()])
```

## 🔧 Error Handling

```text
CacheClusterError
└── NoNodesAvailableError    # empty node list
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style), frozen stats
- Zero comments — names carry the meaning
- Thread-safe nodes via per-instance locks

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi**

---

⭐ Star this repo if you find it useful!
