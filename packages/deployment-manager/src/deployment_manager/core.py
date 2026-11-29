from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Sequence


class DeploymentError(Exception):
    pass


class UnknownEnvironmentError(DeploymentError):
    def __init__(self, name: str) -> None:
        super().__init__(f"unknown environment: {name!r}")


class RollbackUnavailableError(DeploymentError):
    pass


class ReleaseState(str, Enum):
    PENDING = "pending"
    ACTIVE = "active"
    ROLLED_BACK = "rolled_back"


@dataclass
class Release:
    release_id: str
    environment: str
    version: str
    artifact_ref: str
    created_at: float
    state: ReleaseState = ReleaseState.PENDING

    @property
    def is_live(self) -> bool:
        return self.state == ReleaseState.ACTIVE


@dataclass(frozen=True)
class PromotionResult:
    release_id: str
    environment: str
    version: str
    promoted_at: float

    @property
    def promoted(self) -> bool:
        return True


@dataclass
class EnvironmentDefinition:
    name: str
    approval_required: bool = False
    health_check: Callable[[str], bool] | None = None
    history: list[Release] = field(default_factory=list)

    def current_release(self) -> Release | None:
        live = [r for r in self.history if r.state == ReleaseState.ACTIVE]
        return live[-1] if live else None


class DeploymentManager:
    def __init__(self, clock: Callable[[], float] | None = None) -> None:
        self._environments: dict[str, EnvironmentDefinition] = {}
        self._sequence = 0
        self._clock = clock or time.time
        self._approvals: set[str] = set()

    def declare_environment(self, name: str, approval_required: bool = False,
                            health_check: Callable[[str], bool] | None = None) -> "DeploymentManager":
        if name in self._environments:
            raise DeploymentError(f"environment already declared: {name!r}")
        self._environments[name] = EnvironmentDefinition(
            name=name, approval_required=approval_required, health_check=health_check,
        )
        return self

    def _require(self, name: str) -> EnvironmentDefinition:
        env = self._environments.get(name)
        if env is None:
            raise UnknownEnvironmentError(name)
        return env

    def prepare_release(self, environment: str, version: str,
                        artifact_ref: str) -> Release:
        env = self._require(environment)
        self._sequence += 1
        release = Release(
            release_id=f"rel-{self._sequence:04d}",
            environment=env.name,
            version=version,
            artifact_ref=artifact_ref,
            created_at=self._clock(),
        )
        env.history.append(release)
        return release

    def promote(self, release_id: str) -> PromotionResult:
        release = self._find(release_id)
        env = self._require(release.environment)
        if release.state != ReleaseState.PENDING:
            raise DeploymentError(
                f"release {release_id} is {release.state.value}, cannot promote"
            )
        if env.approval_required and release.release_id not in self._approvals:
            raise DeploymentError(
                f"environment {env.name!r} requires approval before promotion"
            )
        if env.health_check is not None and not env.health_check(release.artifact_ref):
            raise DeploymentError("health check failed; promotion aborted")
        for previous in env.history:
            if previous.state == ReleaseState.ACTIVE:
                previous.state = ReleaseState.ROLLED_BACK
        release.state = ReleaseState.ACTIVE
        return PromotionResult(
            release_id=release.release_id,
            environment=release.environment,
            version=release.version,
            promoted_at=self._clock(),
        )

    def rollback(self, environment: str, to_release_id: str) -> Release:
        env = self._require(environment)
        target = next((r for r in env.history if r.release_id == to_release_id), None)
        if target is None or target.environment != environment:
            raise RollbackUnavailableError(f"release not in {environment!r}: {to_release_id}")
        if target.state == ReleaseState.PENDING:
            raise RollbackUnavailableError("cannot roll back to a never-promoted release")
        current = env.current_release()
        if current is not None:
            current.state = ReleaseState.ROLLED_BACK
        target.state = ReleaseState.ACTIVE
        return target

    def approve(self, release_id: str) -> None:
        self._find(release_id)
        self._approvals.add(release_id)

    def _find(self, release_id: str) -> Release:
        for env in self._environments.values():
            for release in env.history:
                if release.release_id == release_id:
                    return release
        raise DeploymentError(f"unknown release: {release_id!r}")

    def status(self) -> dict[str, dict[str, Any]]:
        snapshot: dict[str, dict[str, Any]] = {}
        for name, env in sorted(self._environments.items()):
            current = env.current_release()
            snapshot[name] = {
                "version": current.version if current else None,
                "state": current.state.value if current else "empty",
                "releases": len(env.history),
            }
        return snapshot
