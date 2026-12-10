import json
import pickle
from functools import partial
from pathlib import Path

import pytest

from pyledctrl.compiler import BytecodeCompiler
from pyledctrl.compiler.formats import OutputFormat
from pyledctrl.compiler.plan import Plan
from pyledctrl.compiler.stages import ConstantOutputStage, DummyStage


def replace_path_suffix(path: Path, *, format: OutputFormat):
    match format:
        case OutputFormat.LEDCTRL_BINARY:
            return path.with_suffix(".bin")
        case OutputFormat.LEDCTRL_SOURCE:
            return path.with_suffix(".oled")
        case OutputFormat.LEDCTRL_JSON:
            return path.with_suffix(".json")


def load_source(path: Path, *, format: OutputFormat):
    match format:
        case OutputFormat.LEDCTRL_BINARY:
            return path.read_bytes()
        case OutputFormat.LEDCTRL_SOURCE:
            return path.read_text()
        case OutputFormat.LEDCTRL_JSON:
            return json.loads(path.read_text())


def load_led_test_data():
    data_dir = Path(__file__).parent / "data" / "compiler"

    result, ids = [], []

    for path in data_dir.glob("*.led"):
        to_skip = path.name.startswith("_")
        data = path.read_bytes()
        for format in (
            OutputFormat.LEDCTRL_BINARY,
            OutputFormat.LEDCTRL_JSON,
            OutputFormat.LEDCTRL_SOURCE,
        ):
            if to_skip:
                result.append(pytest.param(data, format, None, marks=pytest.mark.xfail))
            else:
                expected_result_path = replace_path_suffix(path, format=format)
                expected = load_source(expected_result_path, format=format)
                result.append((data, format, expected))
            ids.append(f"{path.stem} to {format.value}")

    return result, ids


class TestCompilationFromLEDFile:
    test_data, test_ids = load_led_test_data()

    @pytest.mark.parametrize("input,format,expected", test_data, ids=test_ids)
    def test_compilation(self, tmp_path: Path, input, format, expected):
        compiler = BytecodeCompiler(optimisation_level=2)

        (tmp_path / "input.led").write_bytes(input)
        out_path = tmp_path / "out"
        compiler.compile(tmp_path / "input.led", str(out_path), output_format=format)

        result = load_source(out_path, format=format)
        if expected is not None:
            assert result == expected
        else:
            assert len(result) > 0


def load_ast_test_data():
    data_dir = Path(__file__).parent / "data" / "compiler"

    result, ids = [], []

    for path in data_dir.glob("*.ast"):
        to_skip = path.name.startswith("_")
        with path.open("rb") as fp:
            data = pickle.load(fp)
        for format in (
            OutputFormat.LEDCTRL_BINARY,
            OutputFormat.LEDCTRL_JSON,
            OutputFormat.LEDCTRL_SOURCE,
        ):
            if to_skip:
                result.append(pytest.param(data, format, None, marks=pytest.mark.xfail))
            else:
                expected_result_path = replace_path_suffix(path, format=format)
                expected = load_source(expected_result_path, format=format)
                result.append((data, format, expected))
            ids.append(f"{path.stem} to {format.value}")

    return result, ids


class TestCompilationFromASTObject:
    test_data, test_ids = load_ast_test_data()

    @pytest.mark.parametrize("input,format,expected", test_data, ids=test_ids)
    def test_compilation(self, tmp_path: Path, input, format, expected):
        compiler = BytecodeCompiler(optimisation_level=2)

        out_path = tmp_path / "out"
        compiler.compile(input, out_path, output_format=format)

        result = load_source(out_path, format=format)
        if expected is not None:
            assert result == expected
        else:
            assert len(result) > 0


def test_callbacks_in_steps():
    value_holder = []

    def set_done(holder, default_output="OK", output=None):
        holder.append(output or default_output)

    plan = Plan()
    plan.add_step(DummyStage()).and_when_done(set_done, value_holder)

    plan.execute()
    assert value_holder == ["OK"]

    new_stage = DummyStage()
    plan.add_step(new_stage)
    decorator = plan.when_step_is_done(new_stage)
    decorator(partial(set_done, value_holder, "OK 2"))

    value_holder.clear()
    plan.execute()
    assert value_holder == ["OK", "OK 2"]

    output_stage = ConstantOutputStage(42)
    plan.add_step(output_stage).mark_as_output()
    plan.when_step_is_done(output_stage, partial(set_done, value_holder, "OK 3"))

    value_holder.clear()
    plan.execute()
    assert value_holder == ["OK", "OK 2", 42]


def test_iter_steps_in_plan():
    plan = Plan()

    stage1 = DummyStage()
    stage2 = DummyStage()
    stage3 = ConstantOutputStage(42)

    plan.add_step(stage2)
    plan.insert_step(stage1, before=stage2)
    plan.insert_step(stage3, after=stage2)

    assert list(plan.iter_steps()) == [stage1, stage2, stage3]
