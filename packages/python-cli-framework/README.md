# cli-framework

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A tiny declarative CLI layer: register commands as plain dataclasses and get flag parsing, choices validation, aliases, `--help`, `--version`, and conventional exit codes — without argparse boilerplate.

## 🚀 Overview

argparse works, but every CLI project ends up rewriting the same glue. `cli-framework` treats commands as data (`Command` + list of `Argument`), parses once into an immutable `ParsedInvocation`, and maps errors to conventional exit codes automatically: usage problems exit `2`, handler failures return whatever the handler returns. No decorators, no import-time magic — just objects you can compose and unit-test directly.

## ✨ Features

- **Declarative commands:** `Argument(name=..., flag=True, multiple=True, choices=(...))`
- **Aliases:** `hi` resolves to the same command as `greet`
- **Choice enforcement:** bad values fail with the allowed set listed in the message
- **Repeatable options:** `--times 1 --times 2` collects into a list
- **Boolean flags:** default to `False` when omitted
- **Conventional exits:** `0` success · `2` usage error · handler's own int for app failures
- **Built-ins:** `-h/--help` prints usage; `-V/--version` prints `prog version`
- **Zero dependencies**

## 🚧 Structure

```
python-cli-framework/
├── src/cli_framework/
│   ├── __init__.py
│   └── core.py
├── tests/
│   └── test_core.py
├── README.md
└── pyproject.toml
```

## 📦 Installation

### For Development

```bash
git clone https://github.com/supremeloki/python-cli-framework.git
cd python-cli-framework
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
```

## 📋 Requirements

- Python 3.11+
- No runtime dependencies

## 🏃 Quick Start

```python
from cli_framework import App, Argument, Command

app = App("deploy", version="1.0.0")

def deploy(target, dry_run=False):
    print(f"deploying {target}" + (" (dry)" if dry_run else ""))
    return 0

app.add(Command(
    name="deploy",
    handler=deploy,
    arguments=[
        Argument(name="target"),
        Argument(name="dry_run", flag=True),
    ],
    help="ship a build",
))

if __name__ == "__main__":
    import sys
    raise SystemExit(app.run(sys.argv[1:]))
```

```bash
python deploy.py prod --dry_run
python deploy.py --help
```

## 🔧 Error Handling

```text
CliError                    (exit 1)
└── UsageError              (exit 2)
    └── CommandNotFoundError
```

## 🧪 Testing

```bash
pytest tests/ -v
```

## 📝 Code Quality

- Full type hints (`X | None` style)
- Zero comments — names carry the meaning
- `ruff` clean

## 📄 License

MIT — see [LICENSE](LICENSE).

## 👤 Author

**Kooroush Masoumi**

---

⭐ Star this repo if you find it useful!
