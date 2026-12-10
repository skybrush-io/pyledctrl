import pytest

from pyledctrl.compiler.ast import (
    Duration,
    EndCommand,
    Node,
    NopCommand,
    SleepCommand,
    WaitUntilCommand,
)
from pyledctrl.compiler.errors import BytecodeParserError
from pyledctrl.parsers.bytecode import BytecodeParser


COMMANDS = [
    (EndCommand(), b"\x00", "end()"),
    (NopCommand(), b"\x01", "nop()"),
    (SleepCommand(duration=Duration(25)), b"\x02\x19", "sleep(duration=0.5)"),
    (WaitUntilCommand(Duration(250)), b"\x03\xfa\x01", "wait_until(timestamp=5)"),
]


@pytest.mark.parametrize("input,output,source", COMMANDS)
def test_simple_commands(input: Node, output: bytes, source: str):
    assert input.to_bytecode() == output
    assert input.to_led_source() == source


@pytest.mark.parametrize(
    "extra_bytes",
    [b"\x40", b"\x04\xff", b"\x02\x80\x80\x80\x80\x01", b"\x0c\x02\x01\x00"],
    ids=["unknown_command", "truncated_command", "invalid_duration", "truncated_loop"],
)
def test_invalid_bytes_after_end_command_are_ignored(extra_bytes: bytes):
    sequence = BytecodeParser().parse(b"\x02\x19\x00" + extra_bytes)

    assert sequence.to_bytecode() == b"\x02\x19\x00"


def test_valid_commands_after_end_command_are_kept():
    bytecode = b"\x02\x19\x00\x02\x32\x00"

    assert BytecodeParser().parse(bytecode).to_bytecode() == bytecode


@pytest.mark.parametrize("bytecode", [b"\x02\x19\x40\x00", b"\x02\x19\x04\xff"])
def test_invalid_bytes_before_end_command_are_rejected(bytecode: bytes):
    with pytest.raises(BytecodeParserError):
        BytecodeParser().parse(bytecode)
