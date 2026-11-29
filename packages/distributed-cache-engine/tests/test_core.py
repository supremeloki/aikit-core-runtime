import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from dist_cache import (
    CacheClusterError,
    CacheNode,
    ConsistentHashRing,
    DistributedCache,
    NoNodesAvailableError,
)


def test_node_roundtrip_and_ttl_expiry():
    node = CacheNode("n1", capacity=10, ttl_default=60)
    node.put("k", "v")
    assert node.get("k") == "v"
    node.put("temp", 1, ttl_seconds=0.01)
    import time
    time.sleep(0.02)
    assert node.get("temp") is None


def test_node_capacity_eviction():
    node = CacheNode("n2", capacity=2)
    node.put("a", 1)
    node.put("b", 2)
    node.put("c", 3)
    assert node.size == 2
    assert node.evictions == 1


def test_invalid_capacity_rejected():
    with pytest.raises(CacheClusterError):
        CacheNode("bad", capacity=0)


def test_ring_maps_keys_stably():
    ring = ConsistentHashRing(["alpha", "beta", "gamma"])
    assert ring.owner("user:42") == ring.owner("user:42")


def test_ring_spreads_keys_across_nodes():
    ring = ConsistentHashRing(["alpha", "beta", "gamma"])
    owners = {ring.owner(f"key:{i}") for i in range(200)}
    assert len(owners) >= 2


def test_ring_requires_nodes():
    with pytest.raises(NoNodesAvailableError):
        ConsistentHashRing([])


def test_replicas_write_to_multiple_nodes():
    nodes = [CacheNode(n) for n in ("a", "b", "c")]
    cluster = DistributedCache(nodes, replicas=2)
    written = cluster.put("shared-key", "value")
    assert written == 2


def test_cluster_read_survives_primary_miss():
    nodes = [CacheNode(n) for n in ("a", "b", "c")]
    cluster = DistributedCache(nodes, replicas=2)
    primary = cluster.ring.owner("resilient")
    nodes_by_name = {n.name: n for n in nodes}
    cluster.put("resilient", "kept")
    nodes_by_name[primary].delete("resilient")
    assert cluster.get("resilient") == "kept"


def test_invalidate_cleans_all_replicas():
    nodes = [CacheNode(n) for n in ("x", "y")]
    cluster = DistributedCache(nodes, replicas=2)
    cluster.put("gone", 7)
    assert cluster.invalidate("gone") >= 1
    assert cluster.get("gone") is None


def test_stats_reported_per_node():
    nodes = [CacheNode(n) for n in ("s1", "s2")]
    cluster = DistributedCache(nodes, replicas=1)
    cluster.put("stat-key", 9)
    cluster.get("stat-key")
    stats = {s.node_name: s for s in cluster.cluster_stats()}
    total_hits = sum(s.hits for s in stats.values())
    assert total_hits == 1


def test_duplicate_node_names_rejected():
    nodes = [CacheNode("dup"), CacheNode("dup")]
    with pytest.raises(CacheClusterError):
        DistributedCache(nodes)
