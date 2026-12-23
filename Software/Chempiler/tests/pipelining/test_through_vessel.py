from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_through_vessel = PipelineTest(
    name="Move through vessel",
    graph=GraphFiles.dmp,
    params={
        "src": "flask_oxone_aq",
        "dest": "rotavap",
        "volume": 15,
        "initial_pump_speed": 10,
        "mid_pump_speed": 10,
        "end_pump_speed": 10,
        "through_nodes": ["flask_separator"],
    },
    pipeline=[
        [
            ("valve_filter", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_filter", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_filter", {"cmd": ("route", 4, -1)}),
            ("valve_dry", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_filter", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_dry", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_dry", {"cmd": ("route", 4, -1)}),
            ("valve_organic", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_dry", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_air", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_organic", {"cmd": ("route", 4, -1)}),
            ("valve_separator", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_air", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_workup", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_separator", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_workup", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_separator", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_workup", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_separator", {"cmd": ("route", 4, -1)}),
            ("valve_rotavap", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_workup", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_rotavap", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_rotavap", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_rotavap", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
        ],
    ],
)


test_move_through_vessel_and_cartridge = PipelineTest(
    name="Move through vessel and cartridge",
    graph=GraphFiles.dmp,
    params={
        "src": "flask_oxone_aq",
        "dest": "rotavap",
        "volume": 15,
        "initial_pump_speed": 10,
        "mid_pump_speed": 10,
        "end_pump_speed": 10,
        "through_nodes": ["flask_separator", "cartridge_drying"],
    },
    pipeline=[
        [
            ("valve_filter", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_filter", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_filter", {"cmd": ("route", 4, -1)}),
            ("valve_dry", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_filter", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_dry", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_dry", {"cmd": ("route", 4, -1)}),
            ("valve_organic", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_dry", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_air", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_organic", {"cmd": ("route", 4, -1)}),
            ("valve_separator", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_air", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_workup", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_separator", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_workup", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_separator", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_workup", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_separator", {"cmd": ("route", 1, -1)}),
            ("valve_rotavap", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_workup", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
            ("pump_rotavap", {"cmd": ("sink", 0), "volume": 15, "speed": 10}),
        ],
        [
            ("valve_rotavap", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_rotavap", {"cmd": ("source", 0), "volume": 15, "speed": 10}),
        ],
    ],
)
