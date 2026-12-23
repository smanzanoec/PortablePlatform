from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_multiple_pump_volumes_through_cartridge_af_rbf = PipelineTest(
    name="Move two pump volumes through cartridge",
    graph=GraphFiles.af_rbf,
    params={
        "src": "rotavap",
        "dest": "buffer_flask",
        "volume": 50.0,
        "src_port": "evaporate",
        "dest_port": 0,
        "speed": None,
        "initial_pump_speed": 5,
        "mid_pump_speed": 5,
        "end_pump_speed": 40,
        "through_nodes": ["cartridge_celite"],
        "use_backbone": True,
    },
    pipeline=[
        [
            ("valve_E", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 25.0, "speed": 5}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_C", {"cmd": ("route", 5, -1)}),
            ("valve_E", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 25.0, "speed": 5}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 25.0, "speed": 5}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_C", {"cmd": ("route", 4, -1)}),
            ("valve_E", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 25.0, "speed": 40}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 25.0, "speed": 5}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_C", {"cmd": ("route", 5, -1)}),
            ("valve_E", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 25.0, "speed": 5}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 25.0, "speed": 5}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 25.0, "speed": 5}),
        ],
        [
            ("valve_C", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 25.0, "speed": 40}),
        ],
    ],
)
test_move_single_pump_volume_through_cartridge_af_rbf = PipelineTest(
    name="Move single pump volume through cartridge",
    graph=GraphFiles.af_rbf,
    params={
        "src": "rotavap",
        "dest": "buffer_flask",
        "volume": 2.0,
        "src_port": "evaporate",
        "dest_port": 0,
        "speed": None,
        "initial_pump_speed": 5,
        "mid_pump_speed": 5,
        "end_pump_speed": 40,
        "through_nodes": ["cartridge_celite"],
        "use_backbone": True,
    },
    pipeline=[
        [
            ("valve_E", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("sink", 0), "volume": 2.0, "speed": 5}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 2.0, "speed": 5}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 2.0, "speed": 5}),
        ],
        [
            ("valve_C", {"cmd": ("route", 5, -1)}),
            ("valve_E", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 2.0, "speed": 5}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 2.0, "speed": 5}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 2.0, "speed": 5}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 2.0, "speed": 5}),
        ],
        [
            ("valve_C", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 2.0, "speed": 40}),
        ],
    ],
)

test_move_multiple_pump_volumes_through_cartridge_alkyl_fluor = PipelineTest(
    name="Move multiple pump volumes through cartridge",
    graph=GraphFiles.alkyl_fluor,
    params={
        "src": "rotavap",
        "dest": "buffer_flask",
        "src_port": "evaporate",
        "dest_port": 0,
        "volume": 40,
        "initial_pump_speed": 20,
        "mid_pump_speed": 30,
        "end_pump_speed": 40,
        "through_nodes": "cartridge_celite_C",
    },
    pipeline=[
        [
            ("valve_F", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_F", {"cmd": ("sink", 0), "volume": 25.0, "speed": 20}),
        ],
        [
            ("valve_F", {"cmd": ("route", 2, -1)}),
            ("valve_E", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_F", {"cmd": ("source", 0), "volume": 25.0, "speed": 30}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 25.0, "speed": 30}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_D", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 25.0, "speed": 30}),
            ("pump_D", {"cmd": ("sink", 0), "volume": 25.0, "speed": 30}),
        ],
        [
            ("valve_D", {"cmd": ("route", 5, -1)}),
            ("valve_E", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_D", {"cmd": ("source", 0), "volume": 25.0, "speed": 20}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 25.0, "speed": 20}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_D", {"cmd": ("route", 1, -1)}),
            ("valve_F", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 25.0, "speed": 30}),
            ("pump_D", {"cmd": ("sink", 0), "volume": 25.0, "speed": 30}),
            ("pump_F", {"cmd": ("sink", 0), "volume": 15.0, "speed": 20}),
        ],
        [
            ("valve_D", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
            ("valve_F", {"cmd": ("route", 2, -1)}),
            ("valve_E", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_D", {"cmd": ("source", 0), "volume": 25.0, "speed": 30}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 25.0, "speed": 30}),
            ("pump_F", {"cmd": ("source", 0), "volume": 15.0, "speed": 30}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 15.0, "speed": 30}),
        ],
        [
            ("valve_C", {"cmd": ("route", 5, -1)}),
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_D", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 25.0, "speed": 40}),
            ("pump_E", {"cmd": ("source", 0), "volume": 15.0, "speed": 30}),
            ("pump_D", {"cmd": ("sink", 0), "volume": 15.0, "speed": 30}),
        ],
        [
            ("valve_D", {"cmd": ("route", 5, -1)}),
            ("valve_E", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_D", {"cmd": ("source", 0), "volume": 15.0, "speed": 20}),
            ("pump_E", {"cmd": ("sink", 0), "volume": 15.0, "speed": 20}),
        ],
        [
            ("valve_E", {"cmd": ("route", 2, -1)}),
            ("valve_D", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_E", {"cmd": ("source", 0), "volume": 15.0, "speed": 30}),
            ("pump_D", {"cmd": ("sink", 0), "volume": 15.0, "speed": 30}),
        ],
        [
            ("valve_D", {"cmd": ("route", 2, -1)}),
            ("valve_C", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_D", {"cmd": ("source", 0), "volume": 15.0, "speed": 30}),
            ("pump_C", {"cmd": ("sink", 0), "volume": 15.0, "speed": 30}),
        ],
        [
            ("valve_C", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_C", {"cmd": ("source", 0), "volume": 15.0, "speed": 40}),
        ],
    ],
)

test_move_single_pump_volume_through_cartridge_dmp = PipelineTest(
    name="Move single pump volume through cartridge",
    graph=GraphFiles.dmp,
    params={
        "src": "flask_oxone_aq",
        "dest": "rotavap",
        "volume": 15,
        "initial_pump_speed": 10,
        "mid_pump_speed": 10,
        "end_pump_speed": 10,
        "through_nodes": ["cartridge_drying"],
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

test_move_through_far_side_pump = PipelineTest(
    name="Move through pump on far side of dest node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": "pump_G",
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 2, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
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

test_move_through_near_side_pump = PipelineTest(
    name="Move through pump on near side of dest node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": "pump_K",
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
        ],
    ],
)

test_move_through_far_side_valve = PipelineTest(
    name="Move through valve on far side of dest node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": "valve_G",
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 2, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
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

test_move_through_near_side_valve = PipelineTest(
    name="Move through valve on near side of dest node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": "valve_K",
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
        ],
    ],
)

test_move_through_cartridge_and_near_side_valve = PipelineTest(
    name="Move through cartridge and valve on near side of dest node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": ["cartridge_MgSO4", "valve_K"],
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_K", {"cmd": ("route", 4, -1)}),
            ("valve_X", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
        ],
    ],
)

test_move_through_near_side_valve_and_cartridge = PipelineTest(
    name="Move through valve on near side of dest node and cartridge",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": ["valve_K", "cartridge_MgSO4"],
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_K", {"cmd": ("route", 4, -1)}),
            ("valve_X", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
        ],
    ],
)

test_move_through_far_side_valve_and_cartridge = PipelineTest(
    name="Move through valve on far side of dest node and cartridge",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": ["valve_G", "cartridge_MgSO4"],
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 2, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 1, -1)}),
            ("valve_K", {"cmd": ("route", 2, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_K", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
        ],
        [
            ("valve_K", {"cmd": ("route", 4, -1)}),
            ("valve_X", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 4, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
        ],
    ],
)

test_move_through_cartridge_and_far_side_valve = PipelineTest(
    name="Move through cartridge and valve on far side of dest node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "flask_nitrogen",
        "dest": "separator",
        "volume": 10,
        "speed": 40,
        "through_nodes": ["cartridge_MgSO4", "valve_G"],
    },
    pipeline=[
        [
            ("valve_X", {"cmd": ("route", 5, -1)}),
        ],
        [
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_K", {"cmd": ("route", 4, -1)}),
            ("valve_X", {"cmd": ("route", 3, -1)}),
        ],
        [
            ("pump_K", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
            ("pump_X", {"cmd": ("sink", 0), "volume": 10, "speed": 40}),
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
            ("valve_Y", {"cmd": ("route", 2, -1)}),
            ("valve_G", {"cmd": ("route", 1, -1)}),
        ],
        [
            ("pump_Y", {"cmd": ("source", 0), "volume": 10, "speed": 40}),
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
