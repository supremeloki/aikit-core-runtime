import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from cli_framework import (
    App,
    Argument,
    Command,
    CommandNotFoundError,
    UsageError,
)


def make_app() -> App:
    app = App("demo", version="1.2.3")
    app.add(Command(
        name="greet",
        handler=lambda name, shout=False, times=None: None,
        arguments=[
            Argument(name="name"),
            Argument(name="shout", flag=True),
            Argument(name="times", multiple=True),
        ],
        help="say hello",
        aliases=("hi",),
    ))
    app.add(Command(
        name="pick",
        handler=lambda color: None,
        arguments=[Argument(name="color", choices=("red", "blue"))],
    ))
    return app


def test_parse_positional_and_flags():
    parsed = make_app().parse(["greet", "koor", "--shout"])
    assert parsed.values == {"name": "koor", "shout": True, "times": []}


def test_multiple_option_collects_list():
    parsed = make_app().parse(["greet", "x", "--times", "1", "--times", "2"])
    assert parsed.values["times"] == ["1", "2"]


def test_alias_resolves():
    parsed = make_app().parse(["hi", "x"])
    assert parsed is not None


def test_unknown_command_raises():
    with pytest.raises(CommandNotFoundError):
        make_app().parse(["nope"])


def test_unknown_option_raises():
    with pytest.raises(UsageError):
        make_app().parse(["greet", "x", "--ghost"])


def test_missing_value_for_option_raises():
    with pytest.raises(UsageError):
        make_app().parse(["greet", "x", "--times"])


def test_missing_required_argument_raises():
    with pytest.raises(UsageError):
        make_app().parse(["greet"])


def test_choice_violation_message_lists_allowed():
    with pytest.raises(UsageError, match=r"pink.*not one of \[red\|blue\]"):
        make_app().parse(["pick", "--color", "pink"])


def test_duplicate_command_rejected():
    app = App("d")
    app.add(Command("run", lambda: None))
    with pytest.raises(UsageError):
        app.add(Command("run", lambda: None))


def test_run_returns_handler_exit_code(capsys):
    app = App("d")
    app.add(Command("fail", lambda: 3))
    assert app.run(["fail"]) == 3


def test_run_maps_cli_error_to_exit_code(capsys):
    app = make_app()
    code = app.run(["nope"])
    assert code == 2
    assert "unknown command" in capsys.readouterr().err


