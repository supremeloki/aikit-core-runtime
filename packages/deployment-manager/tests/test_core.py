import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from deployment_manager import (
    DeploymentError,
    DeploymentManager,
    ReleaseState,
    RollbackUnavailableError,
    UnknownEnvironmentError,
)


@pytest.fixture
def manager():
    app = DeploymentManager()
    app.declare_environment("staging")
    return app


def test_declare_and_prepare(manager):
    release = manager.prepare_release("staging", "v1.0.0", "artifacts/v1.tar")
    assert release.state == ReleaseState.PENDING
    assert not release.is_live


def test_duplicate_environment_rejected():
    app = DeploymentManager()
    app.declare_environment("prod")
    with pytest.raises(DeploymentError):
        app.declare_environment("prod")


def test_unknown_environment_rejected():
    with pytest.raises(UnknownEnvironmentError):
        DeploymentManager().prepare_release("nowhere", "v1", "a")


def test_promotion_activates_and_supersedes_previous():
    app = DeploymentManager()
    app.declare_environment("staging")
    first = app.prepare_release("staging", "v1", "a1")
    app.promote(first.release_id)
    second = app.prepare_release("staging", "v2", "a2")
    app.promote(second.release_id)
    assert first.state == ReleaseState.ROLLED_BACK
    assert second.state == ReleaseState.ACTIVE


def test_double_promotion_rejected(manager):
    release = manager.prepare_release("staging", "v1", "a")
    manager.promote(release.release_id)
    with pytest.raises(DeploymentError):
        manager.promote(release.release_id)


def test_health_check_gates_promotion():
    app = DeploymentManager()
    app.declare_environment("canary",
                            health_check=lambda artifact: artifact != "bad-artifact")
    bad = app.prepare_release("canary", "v-bad", "bad-artifact")
    good = app.prepare_release("canary", "v-good", "good-artifact")
    with pytest.raises(DeploymentError, match="health check"):
        app.promote(bad.release_id)
    assert app.promote(good.release_id).promoted


def test_approval_required_blocks_then_allows():
    app = DeploymentManager()
    app.declare_environment("prod", approval_required=True)
    release = app.prepare_release("prod", "v9", "art-9")
    with pytest.raises(DeploymentError, match="approval"):
        app.promote(release.release_id)
    app.approve(release.release_id)
    assert app.promote(release.release_id).promoted


def test_rollback_restores_previous_version(manager):
    v1 = manager.prepare_release("staging", "v1", "a1")
    manager.promote(v1.release_id)
    v2 = manager.prepare_release("staging", "v2", "a2")
    manager.promote(v2.release_id)
    restored = manager.rollback("staging", v1.release_id)
    assert restored.state == ReleaseState.ACTIVE
    assert v2.state == ReleaseState.ROLLED_BACK


def test_rollback_to_pending_rejected(manager):
    pending = manager.prepare_release("staging", "v0", "a0")
    live = manager.prepare_release("staging", "v1", "a1")
    manager.promote(live.release_id)
    with pytest.raises(RollbackUnavailableError):
        manager.rollback("staging", pending.release_id)


def test_rollback_across_environments_rejected():
    app = DeploymentManager()
    app.declare_environment("dev")
    app.declare_environment("stage2")
    dev_release = app.prepare_release("dev", "v1", "a")
    app.promote(dev_release.release_id)
    with pytest.raises(RollbackUnavailableError):
        app.rollback("stage2", dev_release.release_id)


def test_status_snapshot_reflects_state(manager):
    release = manager.prepare_release("staging", "v3", "a3")
    before = manager.status()["staging"]
    assert before["version"] is None
    manager.promote(release.release_id)
    after = manager.status()["staging"]
    assert after["version"] == "v3"
    assert after["state"] == "active"
