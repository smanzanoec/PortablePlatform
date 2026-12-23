from ..file_paths import GraphFiles
from .utils import PipelineTest

test_move_to_from_same_node = PipelineTest(
    name="Move from node to same node",
    graph=GraphFiles.orgsyn_v83p0193,
    params={
        "src": "phase_B",
        "dest": "phase_B",
        "volume": 50,
    },
    pipeline="error",
)
