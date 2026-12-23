from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_to_pump_on_same_valve = PipelineTest(
    name="Move to pump on same valve",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "phase_B",
        "dest": "pump_Y",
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
            ("pump_Y", {"cmd": ("sink", 0), "volume": 25, "speed": 10}),
        ],
    ],
)

test_move_to_pump_invalid_volume = PipelineTest(
    name="Move to pump with volume greater than dest pump volume",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "phase_B",
        "dest": "pump_Y",
        "volume": 50,
        "initial_pump_speed": 10,
        "mid_pump_speed": 40,
        "end_pump_speed": 60,
    },
    pipeline="error",
)
