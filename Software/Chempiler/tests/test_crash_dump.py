import ChemputerAPI
import SerialLabware

from chempiler import Chempiler

from .file_paths import GraphFiles


def test_crash_dump():

    c = Chempiler(
        experiment_code="test_suite",
        graph_file=GraphFiles.dmp,
        output_dir=".",
        simulation=True,
        device_modules=[ChemputerAPI, SerialLabware],
    )

    water_flask = c.graph.nodes["flask_water"]
    starting_water_volume = water_flask["current_volume"]
    separator = c.graph.nodes["flask_separator"]
    starting_separator_volume = separator["current_volume"]

    c.move("flask_water", "flask_separator", 50)

    after_move_water_volume = water_flask["current_volume"]
    after_move_separator_volume = separator["current_volume"]

    assert starting_water_volume - after_move_water_volume == 50
    assert starting_separator_volume - after_move_separator_volume == -50

    del c

    c = Chempiler(
        experiment_code="test_suite",
        graph_file=GraphFiles.dmp,
        output_dir=".",
        simulation=True,
        device_modules=[ChemputerAPI, SerialLabware],
    )
    water_flask = c.graph.nodes["flask_water"]
    separator = c.graph.nodes["flask_separator"]

    assert water_flask["current_volume"] == starting_water_volume
    assert separator["current_volume"] == starting_separator_volume

    c.rebuild_graph()

    assert water_flask["current_volume"] == after_move_water_volume
    assert separator["current_volume"] == after_move_separator_volume
