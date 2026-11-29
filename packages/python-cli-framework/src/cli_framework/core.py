from __future__ import annotations

import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Sequence


class CliError(Exception):
    exit_code = 1


class UsageError(CliError):
    exit_code = 2


class CommandNotFoundError(UsageError):
    def __init__(self, name: str) -> None:
        super().__init__(f"unknown command: {name!r}")


@dataclass
class Argument:
    name: str
    flag: bool = False
    multiple: bool = False
    default: Any = None
    choices: tuple[str, ...] = ()
    help: str = ""

    @property
    def option_form(self) -> str:
        return f"--{self.name.replace('_', '-')}"


@dataclass
class Command:
    name: str
    handler: Callable[..., int | None]
    arguments: list[Argument] = field(default_factory=list)
    help: str = ""
    aliases: tuple[str, ...] = ()

    def matches(self, token: str) -> bool:
        return token == self.name or token in self.aliases


@dataclass(frozen=True)
class ParsedInvocation:
    command: str
    values: dict[str, Any]


class App:
    def __init__(self, prog: str, version: str = "0.0.0") -> None:
        self.prog = prog
        self.version = version
        self._commands: list[Command] = []

    def add(self, command: Command) -> "App":
        if any(c.name == command.name for c in self._commands):
            raise UsageError(f"duplicate command: {command.name!r}")
        self._commands.append(command)
        return self

    def parse(self, argv: Sequence[str]) -> ParsedInvocation | None:
        if not argv:
            return None
        head, rest = argv[0], list(argv[1:])
        if head in ("-h", "--help"):
            return None
        if head in ("-V", "--version"):
            print(f"{self.prog} {self.version}")
            sys.exit(0)
        command = self._find(head)
        values: dict[str, Any] = {}
        positional_queue = [a for a in command.arguments if not a.flag]
        index = 0
        while index < len(rest):
            token = rest[index]
            if token.startswith("--"):
                option_name = token[2:].replace("-", "_")
                argument = self._argument_for(command, option_name)
                if argument is None:
                    raise UsageError(f"unknown option: {token}")
                if argument.flag:
                    values[argument.name] = True
                    index += 1
                    continue
                if index + 1 >= len(rest):
                    raise UsageError(f"option {token} expects a value")
                value = rest[index + 1]
                self._validate_choice(argument, value)
                if argument.multiple:
                    values.setdefault(argument.name, []).append(value)
                else:
                    values[argument.name] = value
                index += 2
                continue
            if positional_queue:
                argument = positional_queue.pop(0)
                self._validate_choice(argument, token)
                values[argument.name] = token
                index += 1
                continue
            raise UsageError(f"unexpected argument: {token!r}")
        for argument in command.arguments:
            if argument.name in values:
                continue
            if argument.flag:
                values[argument.name] = False
            elif argument.multiple:
                values[argument.name] = []
            elif argument.default is not None or argument.help.startswith("optional"):
                values[argument.name] = argument.default
            else:
                raise UsageError(f"missing required argument: <{argument.name}>")
        return ParsedInvocation(command=head, values=values)

    def run(self, argv: Sequence[str]) -> int:
        try:
            parsed = self.parse(argv)
            if parsed is None:
                self.print_usage()
                return 2
            command = self._find(parsed.command)
            result = command.handler(**parsed.values)
            return 0 if result is None else int(result)
        except CliError as exc:
            print(f"{self.prog}: error: {exc}", file=sys.stderr)
            return exc.exit_code

    def print_usage(self) -> None:
        print(f"usage: {self.prog} <command> [options]")
        for command in sorted(self._commands, key=lambda c: c.name):
            suffix = f" — {command.help}" if command.help else ""
            print(f"  {command.name}{suffix}")

    def _find(self, token: str) -> Command:
        for command in self._commands:
            if command.matches(token):
                return command
        raise CommandNotFoundError(token)

    def _argument_for(self, command: Command, option_name: str) -> Argument | None:
        for argument in command.arguments:
            if argument.name == option_name:
                return argument
        return None

    def _validate_choice(self, argument: Argument, value: str) -> None:
        if argument.choices and value not in argument.choices:
            allowed = "|".join(argument.choices)
            raise UsageError(f"--{argument.name}: {value!r} not one of [{allowed}]")
