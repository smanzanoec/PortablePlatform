
import os
import ChemputerAPI
from chempiler.chempiler import Chempiler
from chemputerxdl.platform import ChemputerPlatform
import pytest
from xdl.errors import XDLTracerError
from xdl.utils.tracer import tracer_tester
from xdl.xdl import XDL


HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, '..', '..', 'files')

@pytest.mark.chemputer
def test_tracer_attributes():
    """Testing getting right steps from the tracer."""
    # Each file has it's own designated step list

    xdl_file = os.path.join(FOLDER, "repeat_parent.xdl")
    xdl_graph = os.path.join(FOLDER, "bigrig.json")

    x = XDL(xdl_file, platform=ChemputerPlatform)
    x.prepare_for_execution(xdl_graph, testing=True)
    tracer = []
    c = Chempiler(
        experiment_code='test',
        output_dir='.',
        graph_file=xdl_graph,
        simulation=True,
        device_modules=[ChemputerAPI],
    )
    x.execute(platform_controller=c, tracer=tracer)

    # Empty list should be true
    test_list_true_1 = []

    # No dict or empty dict both count as "just the step"
    test_list_true_2 = [
        ("Repeat"),
        ("Wait", {}),
        ("Wait"),
        ("Add", {}),
        ("Wait"),
        ("Wait", {}),
        ("Add"),
    ]

    # testing with standard units
    test_list_true_3 = [
        ("Repeat", {"repeats": "2"}),
        ("Wait", {"time": "5 secs"}),
        ("Wait", {"time": "10 secs"}),
        ("Add", {"vessel": "filter", "reagent": "ether", "volume": "20 mL"}),
        ("Wait", {"time": "5 secs"}),
        ("Wait", {"time": "10 secs"}),
        ("Add", {"vessel": "filter", "reagent": "ether", "volume": "20 mL"}),
    ]

    # testing without units
    test_list_true_4 = [
        ("Repeat", {"repeats": "2"}),
        ("Wait", {"time": "5"}),
        ("Wait", {"time": "10"}),
        ("Add", {"vessel": "filter", "reagent": "ether", "volume": "20"}),
        ("Wait", {"time": "5"}),
        ("Wait", {"time": "10"}),
        ("Add", {"vessel": "filter", "reagent": "ether", "volume": "20"}),
    ]

    # testing with non-standard units
    test_list_true_5 = [
        ("Repeat", {"repeats": "2"}),
        ("Wait", {"time": "5 s"}),
        ("Wait", {"time": "10 sec"}),
        ("Add", {"vessel": "filter", "reagent": "ether", "volume": "0.02 L"}),
        ("Wait", {"time": "5 second"}),
        ("Wait", {"time": "10 seconds"}),
        ("Add", {"vessel": "filter", "reagent": "ether", "volume": "20000 uL"}),
    ]
    tracer_tester(tracer, test_list_true_1)
    tracer_tester(tracer, test_list_true_2)
    tracer_tester(tracer, test_list_true_3)
    tracer_tester(tracer, test_list_true_4)
    tracer_tester(tracer, test_list_true_5)

    # Steps are case-sensitive
    test_list_false_1 = [
        ("repeat", {"repeats": "2"}),
    ]

    # wrong value
    test_list_false_2 = [
        ("repeat", {"repeats": "3"}),
    ]

    # non-existent property
    test_list_false_3 = [
        ("repeat", {"pressure": "2"}),
    ]

    # Vessels/Reagents are case-sensitive
    test_list_false_4 = [
        ("Add", {"vessel": "Filter"}),
    ]
    test_list_false_5 = [
        ("Add", {"reagent": "Ether"}),
    ]

    with pytest.raises(XDLTracerError):
        tracer_tester(tracer, test_list_false_1)
    with pytest.raises(XDLTracerError):
        tracer_tester(tracer, test_list_false_2)
    with pytest.raises(XDLTracerError):
        tracer_tester(tracer, test_list_false_3)
    with pytest.raises(XDLTracerError):
        tracer_tester(tracer, test_list_false_4)
    with pytest.raises(XDLTracerError):
        tracer_tester(tracer, test_list_false_5)
