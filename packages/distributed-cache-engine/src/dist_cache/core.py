from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass
from typing import Any, Protocol


class CacheClusterError(Exception):
    pass


class NoNodesAvailableError(CacheClusterError):
    pass


@dataclass(frozen=True)
class NodeStats:
    node_name: str
    entries: int
    hits: int
    misses: int
    evictions: int


class CacheNode:
    def __init__(self, name: str, capacity: int = 256, ttl_default: float | None = 300.0) -> None:
        if capacity < 1:
            raise CacheClusterError("capacity must be >= 1")
        self.name = name
        self._capacity = capacity
        self._ttl = ttl_default
        self._store: dict[str, tuple[Any, float]] = {}
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    @property
    def size(self) -> int:
        with self._lock:
            return len(self._store)

    def _expire_if_needed(self, key: str) -> bool:
        entry = self._store.get(key)
        if entry is None:
            return False
        value, expires_at = entry
        if expires_at is not None and time.monotonic() >= expires_at:
            del self._store[key]
            return False
        return True

    def get(self, key: str) -> Any | None:
        with self._lock:
            if not self._expire_if_needed(key):
                self.misses += 1
                return None
            self.hits += 1
            value, expires_at = self._store[key]
            return value

    def put(self, key: str, value: Any, ttl_seconds: float | None = None) -> None:
        expires = (
            time.monotonic() + (ttl_seconds if ttl_seconds is not None else (self._ttl or 10**9))
        )
        with self._lock:
            if key not in self._store and len(self._store) >= self._capacity:
                oldest_key = min(self._store, key=lambda k: self._store[k][1])
                del self._store[oldest_key]
                self.evictions += 1
            self._store[key] = (value, expires)

    def delete(self, key: str) -> bool:
        with self._lock:
            return self._store.pop(key, None) is not None

    def stats(self) -> NodeStats:
        return NodeStats(
            node_name=self.name,
            entries=self.size,
            hits=self.hits,
            misses=self.misses,
            evictions=self.evictions,
        )


def _hash_ring_position(node_name: str, virtual_index: int) -> int:
    digest = hashlib.sha1(f"{node_name}#{virtual_index}".encode()).hexdigest()
    return int(digest[:8], 16)


class ConsistentHashRing:
    def __init__(self, nodes: Sequence[str], virtual_nodes: int = 64) -> None:
        if not nodes:
            raise NoNodesAvailableError("ring requires at least one node")
        if virtual_nodes < 1:
            raise CacheClusterError("virtual_nodes must be >= 1")
        self._virtual = virtual_nodes
        self._ring: list[tuple[int, str]] = []
        for node in nodes:
            for index in range(virtual_nodes):
                self._ring.append((_hash_ring_position(node, index), node))
        self._ring.sort()

    @property
    def nodes(self) -> tuple[str, ...]:
        return tuple(sorted({name for _, name in self._ring}))

    def owner(self, key: str) -> str:
        position = int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)
        for ring_pos, node in self._ring:
            if ring_pos >= position:
                return node
        return self._ring[0][1]

    def owners_excluding(self, key: str, count: int) -> list[str]:
        position = int(hashlib.sha1(key.encode()).hexdigest()[:8], 16)
        ordered: list[str] = []
        seen: set[str] = set()
        primary = self.owner(key)
        for ring_pos, node in self._ring + self._ring:
            if ring_pos < position and len(ordered) == 0:
                continue
            if node not in seen and node != primary:
                ordered.append(node)
                seen.add(node)
            if len(ordered) >= count:
                break
        return ordered[:count]


class DistributedCache:
    def __init__(self, nodes: Sequence[CacheNode], replicas: int = 1,
                 virtual_nodes: int = 64) -> None:
        if not nodes:
            raise NoNodesAvailableError("cluster needs at least one node")
        names = [n.name for n in nodes]
        if len(names) != len(set(names)):
            raise CacheClusterError("duplicate node names")
        self._nodes = {node.name: node for node in nodes}
        self.replicas = max(1, min(replicas, len(nodes)))
        self.ring = ConsistentHashRing(names, virtual_nodes)

    def put(self, key: str, value: Any, ttl_seconds: float | None = None) -> int:
        written = 0
        for owner in self.ring.owners_excluding(key, count=0)[:0]:
            pass
        primary = self.ring.owner(key)
        self._nodes[primary].put(key, value, ttl_seconds)
        written += 1
        for replica_node in self.ring.owners_excluding(key, count=self.replicas - 1):
            self._nodes[replica_node].put(key, value, ttl_seconds)
            written += 1
        return written

    def get(self, key: str) -> Any | None:
        primary = self.ring.owner(key)
        value = self._nodes[primary].get(key)
        if value is not None:
            return value
        for replica_node in self.ring.owners_excluding(key, count=self.replicas - 1):
            value = self._nodes[replica_node].get(key)
            if value is not None:
                return value
        return None

    def invalidate(self, key: str) -> int:
        removed = 0
        for node_name in self.ring.nodes:
            if self._nodes[node_name].delete(key):
                removed += 1
        return removed

    def cluster_stats(self) -> list[NodeStats]:
        return [self._nodes[name].stats() for name in sorted(self._nodes)]

    @property
    def total_entries(self) -> int:
        return sum(node.size for node in self._nodes.values())
