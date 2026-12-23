import os

import pytest
from chemputerxdl.steps import Add, CMove, Dissolve, Separate, Transfer
from xdl import XDL

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")


@pytest.mark.unit
def test_default_ports():
    """Test that dry step at specific pressure works in filter."""
    xdl_f = os.path.join(FOLDER, "add_default_port.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    correct_ports = [
        "top",  # filter default
        "0",  # reactor default
        "evaporate",  # rotavap default
        "bottom",  # separator default
        "top",  # separator explicit
        "top",
        "0",
        "evaporate",
        ("0", "bottom"),
        ("evaporate", "top"),
        ("0", "0", "bottom"),
    ]
    for step in xdl_obj.steps:
        if isinstance(step, (Add, Dissolve)):
            correct_port = correct_ports.pop(0)
            for substep in step.steps:
                if isinstance(substep, CMove):
                    assert str(substep.to_port) == correct_port

        elif isinstance(step, Transfer):
            correct_from_port, correct_to_port = correct_ports.pop(0)
            for substep in step.steps:
                if isinstance(substep, CMove):
                    assert str(substep.from_port) == correct_from_port
                    assert str(substep.to_port) == correct_to_port

        elif isinstance(step, Separate):
            (
                correct_from_port,
                correct_to_port,
                correct_waste_phase_to_port,
            ) = correct_ports.pop(0)
            assert str(step.from_port) == correct_from_port
            assert str(step.to_port) == correct_to_port
            assert str(step.waste_phase_to_port) == correct_waste_phase_to_port
