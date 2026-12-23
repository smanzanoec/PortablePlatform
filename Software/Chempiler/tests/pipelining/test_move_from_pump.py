from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_from_pump_on_same_valve = PipelineTest(
    name="Move from pump on same valve",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "pump_Y",
        "dest": "phase_B",
        "volume": 25,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_Y", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
    ],
)

test_move_from_pump_on_same_valve_heck = PipelineTest(
    name="Move from pump on same valve",
    graph=GraphFiles.heck,
    params={"src": "pump_Y", "dest": "buffer_flask1", "volume": 19.0},
    pipeline=[
        [
            ("vavle_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 19, "speed": 40}),
        ],
    ],
)

test_move_from_pump_invalid_volume = PipelineTest(
    name="Move from pump with volume greater than src pump volume",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "pump_Y",
        "dest": "phase_B",
        "volume": 50,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline="error",
)

test_move_from_pump_to_different_valve = PipelineTest(
    name="Move from pump to dest on different valve",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "pump_G",
        "dest": "phase_B",
        "volume": 25,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
    ],
)

test_move_from_pump_to_different_valve_through_valve = PipelineTest(
    name="Move from pump to dest on different valve through a specific valve",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "pump_X",
        "dest": "phase_B",
        "volume": 25,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
        "through_nodes": "valve_K",
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 25, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 25, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 25, "speed": 60}),
        ],
    ],
)
