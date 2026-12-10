from io import StringIO
from pathlib import Path

from pyledctrl.cli.utils import execute_and_write_tabular
from pyledctrl.compiler import ast
from pyledctrl.executor import Executor
from pyledctrl.player import Player

import gzip
import pytest


def load_test_data():
    data_dir = Path(__file__).parent / "data" / "executor"

    result, ids = [], []

    for path in data_dir.glob("*.bin"):
        to_skip = path.name.startswith("_")
        if to_skip:
            continue

        data = path.read_bytes()

        expected = path.with_suffix(".tab").read_text()
        result.append((data, False, expected))
        ids.append(f"{path.stem}-False")

        with gzip.open(path.with_suffix(".tab.gz"), mode="rt", encoding="utf-8") as fp:
            expected = fp.read()
        result.append((data, True, expected))
        ids.append(f"{path.stem}-True")

    return result, ids


class TestExecutor:
    test_data, test_ids = load_test_data()

    @pytest.mark.parametrize("input,format,expected", test_data, ids=test_ids)
    def test_executor(self, tmp_path: Path, input, format, expected):
        (tmp_path / "input.bin").write_bytes(input)

        output = StringIO()
        execute_and_write_tabular(str(tmp_path / "input.bin"), output, unroll=format)
        result = output.getvalue().replace("\r", "")

        if expected is not None:
            assert result == expected
        else:
            assert len(result) > 0


RED = ast.RGBColor(255, 0, 0)
BLUE = ast.RGBColor(0, 0, 255)


def execute(*statements):
    """Executes the given statements and returns the timestamp, the color and
    the fade flag of each state.
    """
    sequence = ast.StatementSequence()
    for statement in statements:
        sequence.append(statement)
    return [
        (state.timestamp, tuple(state.color), state.is_fade)
        for state in Executor().execute(sequence)
    ]


@pytest.mark.parametrize("has_end_command", [False, True])
def test_hold_at_end_of_program_is_reported(has_end_command: bool):
    statements = [ast.SetColorCommand(RED, ast.Duration(500))]
    if has_end_command:
        statements.append(ast.EndCommand())

    assert execute(*statements) == [
        (0, (255, 0, 0), False),
        (10, (255, 0, 0), False),
    ]


def test_hold_after_fade_at_end_of_program_is_reported():
    assert execute(
        ast.FadeToColorCommand(RED, ast.Duration(50)),
        ast.SetColorCommand(BLUE, ast.Duration(50)),
        ast.EndCommand(),
    ) == [
        (0, (0, 0, 0), False),
        (1, (255, 0, 0), True),
        (1, (0, 0, 255), False),
        (2, (0, 0, 255), False),
    ]


@pytest.mark.parametrize(
    "last_statement",
    [
        ast.SetColorCommand(BLUE, ast.Duration(0)),
        ast.SleepCommand(ast.Duration(50)),
        ast.FadeToColorCommand(BLUE, ast.Duration(50)),
        ast.WaitUntilCommand(ast.Duration(200)),
    ],
    ids=["set_color", "sleep", "fade_to_color", "wait_until"],
)
def test_end_of_program_is_not_reported_twice(last_statement):
    states = execute(
        ast.SetColorCommand(RED, ast.Duration(50)),
        ast.FadeToColorCommand(BLUE, ast.Duration(50)),
        last_statement,
        ast.EndCommand(),
    )

    assert len(states) == len(set(states))


def test_player_plays_hold_at_end_of_program():
    player = Player.from_bytes(bytes([0x04, 255, 0, 0, 50, 0x00]))

    assert len(list(player.iterate(fps=25))) == 26


def test_wait_until_command_counts_frames():
    assert execute(
        ast.SetColorCommand(RED, ast.Duration(0)),
        ast.WaitUntilCommand(ast.Duration(75)),
        ast.SetColorCommand(BLUE, ast.Duration(0)),
    ) == [
        (0, (255, 0, 0), False),
        (1.5, (255, 0, 0), False),
        (1.5, (0, 0, 255), False),
    ]


def test_wait_until_command_does_not_go_back_in_time():
    assert execute(
        ast.SleepCommand(ast.Duration(100)),
        ast.WaitUntilCommand(ast.Duration(75)),
        ast.SleepCommand(ast.Duration(50)),
    ) == [
        (2, (0, 0, 0), False),
        (2, (0, 0, 0), False),
        (3, (0, 0, 0), False),
    ]
