# deployment-manager

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A release orchestration manager: multi-environment promotion with health-check gates, approval workflows, automatic supersession of previous releases, and instant rollback to any promoted version.

## 🚀 Overview

Deployments go wrong; the manager's job is making recovery boring. `deployment-manager` declares environments (staging/canary/prod) each with optional **health-check gates** and **approval requirements**. Releases move `PENDING → ACTIVE → ROLLED_BACK`: promoting a release automatically supersedes whatever was live, health failures abort before any state changes, and rollback restores any previously-promoted release in one call — never a pending one.

## ✨ Features

- **Environment registry:** per-environment approval flags and health-check hooks
- **Promotion gates:** health check failure and missing approval abort with precise messages — no partial state
- **Automatic supersession:** promoting v2 marks v1 `ROLLED_BACK` atomically
- **One-call rollback:** restore any promoted release; rolling back to a never-promoted release rejected
- **Status snapshot:** current version/state/release-count per environment in one call
- **Injectable clock:** deterministic timestamps for tests

## 🚧 Structure

```
deployment-manager/
├── src/deployment_manager/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/deployment-manager.git
cd deployment-manager
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from deployment_manager import DeploymentManager

app = (
    DeploymentManager()
    .declare_environment("staging")
    .declare_environment("prod", approval_required=True,
                         health_check=lambda artifact: probe(artifact))
)

v1 = app.prepare_release("staging", "1.0.0", "artifacts/1.0.tar")
app.promote(v1.release_id)
print(app.status()["staging"])
```

### Rollback after a bad deploy

```python
v2 = app.prepare_release("staging", "2.0.0", "artifacts/2.0.tar")
app.promote(v2.release_id)          # oops
restored = app.rollback("staging", v1.release_id)
assert restored.version == "1.0.0"
```

## 🔧 Error Handling

```text
DeploymentError
├── UnknownEnvironmentError      # operations on undeclared environments
├── RollbackUnavailableError     # cross-environment or pending-release rollbacks
└── promotion gate failures      # approvals, health checks, double promotion
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style), frozen promotion results
- Zero comments — names carry the meaning
- Approval tracking via explicit set — no magic attribute mutation

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi** - [kooroushmasoumi@gmail.com](mailto:kooroushmasoumi@gmail.com)

---

⭐ Star this repo if you find it useful!
