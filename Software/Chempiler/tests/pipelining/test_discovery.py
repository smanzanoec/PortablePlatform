from ..file_paths import GraphFiles
from .utils import PipelineTest

test_discovery_move_pump_volume_through_two_valves_to_node_on_same_valve = PipelineTest(
    name="Move pump volume through two valves to node on same valve",
    graph=GraphFiles.discovery,
    params={
        "src": "reactor_7",
        "dest": "waste_7",
        "volume": 5,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_5", {"cmd": ("route", 2, -1)}),
            ("valve_7", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_51", {"cmd": ("sink", 0), "volume": 5, "speed": 10}),
        ],
        [
            ("valve_5", {"cmd": ("route", 2, -1)}),
            ("valve_7", {"cmd": ("route", -1, 3)}),
        ],
        [
            ("pump_51", {"cmd": ("source", 0), "volume": 5, "speed": 60}),
        ],
    ],
)

test_discovery_move_multiple_pump_volumes_through_two_valves_to_node_on_same_valve = (
    PipelineTest(
        name="Move multiple pump volumes through two valves to node on same valve",
        graph=GraphFiles.discovery,
        params={
            "src": "reactor_7",
            "dest": "waste_7",
            "volume": 10,
            "initial_pump_speed": 10,
            "mid_pump_speed": 40,
            "end_pump_speed": 60,
        },
        pipeline=[
            [
                ("valve_5", {"cmd": ("route", 2, -1)}),
                ("valve_7", {"cmd": ("route", 1, -1)}),
            ],
            [
                ("pump_51", {"cmd": ("sink", 0), "volume": 5, "speed": 10}),
            ],
            [
                ("valve_5", {"cmd": ("route", 2, -1)}),
                ("valve_7", {"cmd": ("route", -1, 3)}),
            ],
            [
                ("pump_51", {"cmd": ("source", 0), "volume": 5, "speed": 60}),
            ],
            [
                ("valve_5", {"cmd": ("route", 2, -1)}),
                ("valve_7", {"cmd": ("route", 1, -1)}),
            ],
            [
                ("pump_51", {"cmd": ("sink", 0), "volume": 5, "speed": 10}),
            ],
            [
                ("valve_5", {"cmd": ("route", 2, -1)}),
                ("valve_7", {"cmd": ("route", -1, 3)}),
            ],
            [
                ("pump_51", {"cmd": ("source", 0), "volume": 5, "speed": 60}),
            ],
        ],
    )
)

test_discovery_move_pump_volume_through_two_valves_to_node_on_different_valve = (
    PipelineTest(
        name="Move pump volume through two valves to node on different valve",
        graph=GraphFiles.discovery,
        params={
            "src": "reactor_7",
            "dest": "waste_6",
            "volume": 5,
            "initial_pump_speed": 10,
            "mid_pump_speed": 40,
            "end_pump_speed": 60,
        },
        pipeline=[
            [
                ("valve_5", {"cmd": ("route", 2, -1)}),
                ("valve_7", {"cmd": ("route", 1, -1)}),
                ("valve_3", {"cmd": ("route", -1, 3)}),
            ],
            [
                ("pump_51", {"cmd": ("sink", 0), "volume": 5, "speed": 10}),
            ],
            [
                ("valve_5", {"cmd": ("route", 1, -1)}),
            ],
            [
                ("pump_51", {"cmd": ("source", 0), "volume": 5, "speed": 60}),
            ],
        ],
    )
)

test_discovery_move_multiple_pump_volumes_through_two_valves_to_node_on_different_valve = PipelineTest(
    name="Move multiple pump volumes through two valves to node on different valve",
    graph=GraphFiles.discovery,
    params={
        "src": "reactor_7",
        "dest": "waste_6",
        "volume": 10,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline=[
        [
            ("valve_5", {"cmd": ("route", 2, -1)}),
            ("valve_7", {"cmd": ("route", 1, -1)}),
            ("valve_3", {"cmd": ("route", -1, 3)}),
        ],
        [
            ("pump_51", {"cmd": ("sink", 0), "volume": 5, "speed": 10}),
        ],
        [
            ("valve_5", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_51", {"cmd": ("source", 0), "volume": 5, "speed": 60}),
        ],
        [
            ("valve_5", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_51", {"cmd": ("sink", 0), "volume": 5, "speed": 10}),
        ],
        [
            ("valve_5", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_51", {"cmd": ("source", 0), "volume": 5, "speed": 60}),
        ],
    ],
)
