import os

import pytest
from chemputerxdl.steps import (
    CConnect,
    Evacuate,
    StartVacuum,
    StopVacuum,
    SwitchArgon,
    SwitchVacuum,
    Wait,
)
from xdl import XDL
from xdl.steps import Repeat

from ...utils import generic_chempiler_test, test_step

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")

correct_steps = [
    (CConnect, {"from_vessel": "filter", "to_vessel": "vacuum_flask"}),
    (Wait, {"time": 60}),
    (CConnect, {"from_vessel": "flask_nitrogen", "to_vessel": "filter"}),
    (Wait, {"time": 60}),
]


@pytest.mark.unit
def test_evacuate():
    xdl_f = os.path.join(FOLDER, "evacuate.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    generic_chempiler_test(xdl_f, graph_f)
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    for step in xdl_obj.steps:
        if isinstance(step, Evacuate):
            assert len(step.steps) == 7
            assert isinstance(step.steps[0], StartVacuum)
            assert step.steps[0].vessel == "vacuum_flask"
            assert isinstance(step.steps[1], CConnect)
            assert isinstance(step.steps[2], Wait)
            assert step.steps[2].time == 120
            assert isinstance(step.steps[3], CConnect)
            assert isinstance(step.steps[4], Wait)
            assert isinstance(step.steps[-2], Repeat)
            assert isinstance(step.steps[-1], StopVacuum)
            assert step.steps[-1].vessel == "vacuum_flask"
            assert step.steps[-2].repeats == Evacuate.DEFAULT_PROPS["evacuations"] - 1

            for i, substep in enumerate(step.steps[-2].children):
                test_step(substep, correct_steps[i])


@pytest.mark.unit
def test_evacuate_pneumatic_controller():
    xdl_f = os.path.join(FOLDER, "evacuate.xdl")
    graph_f = os.path.join(FOLDER, "pneumatic_controller.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    for step in xdl_obj.steps:
        if isinstance(step, Evacuate):
            assert len(step.steps) == 2
            assert isinstance(step.steps[0], Repeat)
            assert len(step.steps[0].children) == 2
            vacuum = step.steps[0].children[0]
            argon = step.steps[0].children[1]
            assert isinstance(vacuum, SwitchVacuum)
            assert vacuum.vessel == step.vessel
            assert isinstance(argon, SwitchArgon)
            assert argon.vessel == step.vessel
            assert argon.pressure == "high"
            assert isinstance(step.steps[1], SwitchArgon)
            assert step.steps[1].vessel == step.vessel
            assert step.steps[1].pressure == "low"
