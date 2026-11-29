# event-driven-framework

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An event-driven architecture kit: pub/sub bus with dead-letter collection, saga orchestration with automatic compensation, and replayable event logs with projections — distributed patterns, single process.

## 🚀 Overview

The flagship backend framework of the 2025 roadmap. `event-driven-framework` assembles three battle-tested patterns on one `InMemoryBus`: **Sagas** run multi-step workflows where any failure automatically compensates completed steps in reverse order (reserve → charge → on decline, un-reserve); **Replay logs** record every event and re-deliver them to fresh handlers up to an arbitrary sequence number; **Projections** maintain read-model counters/state by subscribing to event streams.

## ✨ Features

- **Correlated events:** frozen `Event` dataclass; `derive()` chains child events under one correlation ID
- **Dead-letter safety:** failing handlers never crash publishers; failed events land in the dead-letter list
- **Saga runner:** ordered step execution, reverse-order compensation, typed `SagaFailedError` naming the exact failing step
- **Failure visibility:** sagas publish `saga.<name>.failed` events for monitoring
- **Replay log:** full or partial (`up_to_sequence`) re-delivery to rebuilt handlers
- **Projection base:** subscribe a read model; `version` increments per handled event
- **Zero dependencies**

## 🚧 Structure

```
event-driven-framework/
├── src/event_framework/
│   ├── __init__.py
│   ├── core.py
│   ├── projections/
│   └── sagas/
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/event-driven-framework.git
cd event-driven-framework
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from event_framework import InMemoryBus, SagaRunner, StepDefinition

bus = InMemoryBus()
bus.on("order.placed", lambda e: print("order!", e.payload))

### Payment saga

runner = SagaRunner(InMemoryBus())
steps = [
    StepDefinition("reserve", reserve_inventory, release_inventory),
    StepDefinition("charge", charge_card, refund_card),
]
context = runner.run("payment", steps, {"order_id": 42, "amount": 100})
```

### Replay log + projection

```python
log = ReplayLog()
for event in produced_events:
    log.record(event)
log.assign_sequences()
log.replay(fresh_bus, up_to_sequence=10)
```

## 🔧 Error Handling

```text
FrameworkError
├── SagaFailedError      # .failed_step + .cause; compensation already ran
└── ProjectionError      # apply() not implemented by subclass
```

Handler exceptions inside the bus are contained — they fill dead letters, never propagate.

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style), frozen events
- Zero comments — names carry the meaning
- Compensation order tested explicitly (reverse of completion)

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi**

---

⭐ Star this repo if you find it useful!
