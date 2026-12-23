from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_chooses_path_with_valid_ports = PipelineTest(
    name="Test that move does not attempt to go through rotavap when ports do not allow it",
    graph=GraphFiles.chemify111,
    params={
        "src": "flask_CH2Cl2",
        "dest": "waste_K",
        "volume": 5,
    },
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("valve_Y", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("valve_K", {"cmd": ("route", 0, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
        ],
    ],
)

test_move_avoids_cartridge_unless_given_as_through_node = PipelineTest(
    name="Test that move does not use cartridges in paths if they are not given as through nodes",
    graph=GraphFiles.orgsyn_v86p0194_step_b,
    params={
        "src": "tetrahydrofuran",
        "dest": "Waste_H",
        "volume": 5,
    },
    pipeline=[
        [
            ("Valve_C", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("Pump_C", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("Valve_C", {"cmd": ("route", 1, -1)}),
            ("Valve_D", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("Pump_C", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("Pump_D", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("Valve_D", {"cmd": ("route", 1, -1)}),
            ("Valve_E", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("Pump_D", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("Pump_E", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("Valve_E", {"cmd": ("route", 1, -1)}),
            ("Valve_F", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("Pump_E", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("Pump_F", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("Valve_F", {"cmd": ("route", 1, -1)}),
            ("Valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("Pump_F", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("Pump_G", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("Valve_G", {"cmd": ("route", 1, -1)}),
            ("Valve_H", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("Pump_G", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("Pump_H", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("Valve_H", {"cmd": ("route", 0, -1)}),
        ],
        [
            ("Pump_H", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
        ],
    ],
)

test_move_from_pump_to_pump = PipelineTest(
    name="Move from a pump to another pump",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "pump_H",
        "dest": "pump_Y",
        "volume": 5,
    },
    pipeline=[
        [
            ("valve_H", {"cmd": ("route", 1, -1)}),
            ("valve_G", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_H", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("pump_G", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
        [
            ("valve_G", {"cmd": ("route", 1, -1)}),
            ("valve_Y", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_G", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("pump_Y", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
    ],
)

test_move_from_pump_to_pump_through_cartridge = PipelineTest(
    name="Move from a pump to another pump through a cartridge",
    graph=GraphFiles.lipo,
    params={
        "src": "pump_extruder_1",
        "dest": "pump_extruder_2",
        "volume": 5,
        "through_nodes": "membrane_1",
    },
    pipeline=[
        [
            ("valve_extruder_1", {"cmd": ("route", 3, -1)}),
            ("valve_extruder_2", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_extruder_1", {"cmd": ("source", 0), "volume": 5, "speed": 40}),
            ("pump_extruder_2", {"cmd": ("sink", 0), "volume": 5, "speed": 40}),
        ],
    ],
)
