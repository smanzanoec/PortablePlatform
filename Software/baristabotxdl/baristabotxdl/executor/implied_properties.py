from typing import Dict, List
from networkx import MultiDiGraph

# XDL
from xdl.steps import Step, NON_RECURSIVE_ABSTRACT_STEPS
from xdl.hardware import Hardware

# Relative
from .utils import VesselContents
from .tracking import iter_vessel_contents
from .constants import (
    TRANSFER_ALL_VOLUME_FACTOR,
    CLEAN_VESSEL_BOILING_POINT_FACTOR,
    SOLVENT_BOILING_POINTS
)
from ..steps import CMove, Filter

def add_all_volumes_to_step(
    graph: MultiDiGraph,
    step: Step,
    vessel_contents: Dict[str, VesselContents],
    definite: bool
):
    """Adds volumes to each movement step

    Args:
        step (Step): Step to add volume to
        vessel_contents (dict): Contents of the vessel
        definite (bool): Definite flag from iter_vessel_contents, means that
            volumes in vessel_contents are definitely correct.

    Raises:
        XDLError: Missing desired flask
    """

    # Step is of the CMove variety
    if type(step) in [CMove]:
        # Volume is the total volume of the container
        if step.volume == 'all':
            step.transfer_all = True

            # Step from vessel is present in vessel contents
            if definite and step.from_vessel in vessel_contents:
                # Recalculate volume
                step.volume = (
                    vessel_contents[step.from_vessel].volume
                    * TRANSFER_ALL_VOLUME_FACTOR
                )

            # Not present in vessel contents, set from max volume of vessel
            # in the graph
            else:
                step.volume = graph.nodes[step.from_vessel]['max_volume']

    # Apply method to substeps of recursive steps
    if not isinstance(step, NON_RECURSIVE_ABSTRACT_STEPS):
        for substep in step.steps:
            add_all_volumes_to_step(
                graph, substep, vessel_contents, definite)

def add_all_volumes(
    graph: MultiDiGraph,
    graph_hardware: Hardware,
    steps: List[Step]
) -> None:
    """When volumes in CMove commands are specified by 'all', change
    these to max_volume of vessel.
    """
    prev_vessel_contents = None

    # Iterate through the vessel contents
    for _, step, vessel_contents, definite in iter_vessel_contents(
        steps, graph_hardware
    ):
        # Apply volume additions
        add_all_volumes_to_step(graph, step, prev_vessel_contents, definite)
        prev_vessel_contents = vessel_contents

