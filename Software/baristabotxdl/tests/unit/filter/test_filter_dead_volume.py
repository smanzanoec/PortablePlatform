import os

import pytest
from xdl import XDL

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")


@pytest.mark.unit
def test_remove_filter_dead_volume():
    """Test that RemoveFilterDeadVolume is only added before Filter
    steps, otherwise dead volume should just become part of reaction
    mixture."""
    xdl_f = os.path.join(FOLDER, "AlkylFluor.xdl")
    graph_f = os.path.join(FOLDER, "AlkylFluor_graph.graphml")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, interactive=False)
    for i, step in enumerate(xdl_obj.steps):
        if step.name == "RemoveFilterDeadVolume":
            if i + 2 < len(xdl_obj.steps):
                assert xdl_obj.steps[i + 2].name == "Filter"
        elif step.name == "Filter":
            if i - 2 >= 0:
                assert xdl_obj.steps[i - 2].name == "RemoveFilterDeadVolume"
