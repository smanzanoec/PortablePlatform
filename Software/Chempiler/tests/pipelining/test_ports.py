from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_with_no_ports = PipelineTest(
    name="Move with no ports given to test that default ports are assigned correctly",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "rotavap",
        "dest": "waste_Y",
        "volume": 10,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 10}),
        ],
        [
            ("valve_X", {"cmd": ("route", 2, -1)}),
            ("valve_K", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
        ],
        [
            ("valve_K", {"cmd": ("route", 2, -1)}),
            ("valve_Y", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 0, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 60}),
        ],
    ],
)

test_move_to_invalid_port = PipelineTest(
    name="Move to impossible port",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "reactor",
        "dest": "separator",
        "volume": 50,
        "dest_port": "top",
    },
    pipeline="error",
)
