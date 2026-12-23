import os

import pytest
from xdl import XDL

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")


@pytest.mark.unit
def test_standby_mode():
    """Standby mode test."""
    xdl_f = os.path.join(FOLDER, "standby.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")

    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)

    for step in xdl_obj.steps:
        if step.name == "Standby":
            assert len(step.steps[0].children) == 2
