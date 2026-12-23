import os

import pytest
from chemputerxdl.constants import DEFAULT_FILTER_EXCESS_REMOVE_FACTOR
from chemputerxdl.steps import CMove, WashSolid
from xdl import XDL

from ...utils import generic_chempiler_test

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")


@pytest.mark.unit
def test_wash_solid():
    """Test that WashSolid step works with temperature property."""
    xdl_f = os.path.join(FOLDER, "wash_solid.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    generic_chempiler_test(xdl_f, graph_f)


@pytest.mark.unit
def test_wash_solid_stirring():
    """Test that WashSolid step stir property works."""
    xdl_f = os.path.join(FOLDER, "wash_solid.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)

    check_steps = xdl_obj.steps[:-1]
    assert "StartStir" in [step.name for step in check_steps[-1].steps]


@pytest.mark.unit
def test_wash_solid_dead_volume():
    """Test that WashSolid takes dead volume into account when deciding
    volume to withdraw."""
    xdl_fs = [
        os.path.join(FOLDER, "wash_solid.xdl"),
        os.path.join(FOLDER, "wash_in_rotavap.xdl"),
    ]
    graph_f = os.path.join(FOLDER, "bigrig.json")
    for xdl_f in xdl_fs:
        xdl_obj = XDL(xdl_f)
        xdl_obj.prepare_for_execution(graph_f, testing=True)

        check_steps = xdl_obj.steps[:-1]
        for step in check_steps:
            if isinstance(step, WashSolid):
                if step.vessel_type == "filter":
                    for substep in step.steps:
                        if isinstance(substep, CMove):
                            assert step.filter_dead_volume == 10
                            assert step.steps[-4].volume == 10 + (
                                DEFAULT_FILTER_EXCESS_REMOVE_FACTOR * step.volume
                            )
                else:
                    assert step.filter_dead_volume is None
