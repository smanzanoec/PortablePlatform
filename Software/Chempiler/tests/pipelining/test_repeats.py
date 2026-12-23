from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_with_repeats = PipelineTest(
    name="Move less than one pump volume with 3 repeats",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_water",
        "dest": "waste_G",
        "volume": 3,
        "speed": None,
        "initial_pump_speed": 5,
        "mid_pump_speed": 20,
        "end_pump_speed": 40,
        "use_backbone": True,
        "repeats": 3,
    },
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 3, "speed": 5}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 3, "speed": 20}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 3, "speed": 20}),
        ],
        [
            ("valve_G", {"cmd": ("route", 0, -1)}),
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 3, "speed": 40}),
            ("pump_H", {"cmd": ("sink", 0), "volume": 3, "speed": 5}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 3, "speed": 20}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 3, "speed": 20}),
        ],
        [
            ("valve_G", {"cmd": ("route", 0, -1)}),
            ("valve_H", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 3, "speed": 40}),
            ("pump_H", {"cmd": ("sink", 0), "volume": 3, "speed": 5}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 3, "speed": 20}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 3, "speed": 20}),
        ],
        [
            ("valve_G", {"cmd": ("route", 0, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 3, "speed": 40}),
        ],
    ],
)
