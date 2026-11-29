# async-event-bus

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

An asyncio-native event bus: typed subscriptions with priorities, middleware chains, retry support, and publish history — decouple your components without losing order.

## 🚀 Overview

Components that call each other directly become untestable. `async-event-bus` lets them publish `Event` objects instead: handlers subscribe by type with explicit priority, middleware (logging, retry, auth) wraps every dispatch, and publish history records every fan-out. Missing handlers raise — or use `publish_quiet` for fire-and-forget.

## ✨ Features

- **Priority ordering:** high-priority handlers run first
- **Middleware chains:** composable wrappers around every handler call
- **Retry middleware:** built-in transient-failure recovery
- **Quiet mode:** `publish_quiet` never raises on missing handlers
- **History:** every publish recorded with fan-out count
- **Zero dependencies**

## 🚧 Structure

```
async-event-bus/
├── src/async_bus/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

```bash
git clone https://github.com/supremeloki/async-event-bus.git
cd async-event-bus
pip install -e ".[dev]"
```

## 🏃 Quick Start

```python
import asyncio
from async_bus import AsyncEventBus, Event, logging_middleware

bus = AsyncEventBus(middleware=[logging_middleware(print)])
bus.subscribe("order.placed", lambda e: e.payload["total"] * 2)

asyncio.run(bus.publish(Event("order.placed", {"total": 5})))
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi**

---

⭐ Star this repo if you find it useful!
