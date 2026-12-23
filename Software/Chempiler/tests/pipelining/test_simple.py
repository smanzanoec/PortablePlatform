from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_one_pump_volume = PipelineTest(
    name="Move less than one pump volume",
    graph=GraphFiles.orgsyn_v83p0193,
    params={"src": "flask_water", "dest": "separator", "volume": 10, "speed": 40},
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
        ],
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
        ],
    ],
)

test_move_two_pump_volumes = PipelineTest(
    name="Move two pump volumes",
    graph=GraphFiles.orgsyn_v83p0193,
    params={"src": "flask_water", "dest": "separator", "volume": 40, "speed": 40},
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 15, "speed": 40}),
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 15, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 15, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 15, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 15, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 15, "speed": 40}),
        ],
    ],
)

test_move_exactly_two_pump_volumes = PipelineTest(
    name="Move exactly two pump volumes",
    graph=GraphFiles.orgsyn_v83p0193,
    params={"src": "flask_water", "dest": "separator", "volume": 50, "speed": 40},
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
    ],
)

test_move_exactly_four_pump_volumes = PipelineTest(
    name="Move exactly four pump volumes",
    graph=GraphFiles.orgsyn_v83p0193,
    params={"src": "flask_water", "dest": "separator", "volume": 100, "speed": 40},
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
    ],
)

test_move_two_pump_volumes_to_dest_on_same_valve = PipelineTest(
    name="Move two pump volumes to dest on same valve",
    graph=GraphFiles.orgsyn_v83p0193,
    params={"src": "flask_water", "dest": "reactor", "volume": 50, "speed": 40},
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
    ],
)

test_move_dest_same_valve_varied_pump_speeds = PipelineTest(
    name="Move to dest on same valve, with different initial, mid and end pump speeds",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "phase_B",
        "dest": "separator",
        "volume": 50,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_Y", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
    ],
)

test_move_dest_different_valve_varied_pump_speeds = PipelineTest(
    name="Move to dest on different valve, with different initial, mid and end pump speeds",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "phase_B",
        "dest": "reactor",
        "volume": 50,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_Y", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 2, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 5, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_H", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 2, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_H", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
        [
            ("valve_G", {"cmd": ("route", 2, -1)}),
            ("valve_H", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_H", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
    ],
)

test_move_eight_pump_volumes = PipelineTest(
    name="Move eight pump volumes",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_hexane",
        "dest": "separator",
        "volume": 200,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 40,
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
        ],
    ],
)
