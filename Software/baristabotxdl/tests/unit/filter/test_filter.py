import os

import pytest
from chemputerxdl.steps import Filter, StartStir, StopStir
from xdl import XDL

from ...utils import generic_chempiler_test

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")


@pytest.mark.unit
def test_filter_with_stirring():
    """Test that Filter step works with stirring."""
    xdl_f = os.path.join(FOLDER, "filter_with_stirring.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    for step in xdl_obj.steps:
        if isinstance(step, Filter):
            assert isinstance(step.steps[0], StartStir)
            assert isinstance(step.steps[2], StopStir)
    generic_chempiler_test(xdl_f, graph_f)


@pytest.mark.unit
def test_filter_without_stirring():
    """Test that Filter step stir works without stirring."""
    xdl_f = os.path.join(FOLDER, "filter_without_stirring.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    for step in xdl_obj.steps:
        if isinstance(step, Filter):
            assert isinstance(step.steps[0], StopStir)
    generic_chempiler_test(xdl_f, graph_f)


@pytest.mark.unit
def test_filter_inline():
    """Test that Filter step stir works with inline filter."""
    xdl_f = os.path.join(FOLDER, "filter_inline.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    generic_chempiler_test(xdl_f, graph_f)


@pytest.mark.unit
def test_filter_use_filtrate():
    """Test that no vacuum applied when using filtrate."""
    xdl_f = os.path.join(FOLDER, "filter_inline.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, testing=True)
    for step in xdl_obj.steps:
        if step.name == "Filter":
            assert (
                not any(step.name == "ApplyVacuum" for step in xdl_obj.steps)
                and step.vacuum_attached
            )
