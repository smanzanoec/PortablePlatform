from typing import List
from networkx import MultiDiGraph

# XDL
from xdl.steps import Step, NON_RECURSIVE_ABSTRACT_STEPS
from xdl.reagents import Reagent

# Relative
from ..steps import (
    SetStirRate, CStir, CMove, Add, StartStir, StopStir, StartHeatChill,
    StopHeatChill, Shutdown, Filter, MonitorPressure, CStartRecording,
    CSetRecordingSpeed
)
from ..constants import DEFAULT_STIR_SPEED, DEFAULT_STIR_REAGENT_FLASK_SPEED
from ..utils.execution import graph_flasks

###################
# Set Stir Speeds #
###################

def set_all_stir_speeds(steps: List[Step]) -> None:
    """Set stir RPM to default at start of procedure for all stirrers
    used in procedure.
    """

    # List for stirring vessels
    stir_vessels = []

    # Iterate through steps and get stirring vessels
    for step in steps:
        stir_vessels.extend(get_stir_vessels(step))

    # Add CSetStirRate step for each vessel
    for vessel in sorted(list(set(stir_vessels))):
        steps.insert(0, SetStirRate(vessel, DEFAULT_STIR_SPEED))

def get_stir_vessels(step: Step):
    """Get vessels being stirred using CStir in substeps of given step.

    Args:
        step (Step): Step to find vessels being stirred.

    Returns:
        List[str]: List of vessels being stirred in given step.
    """

    # List to hold stirring vessels
    stir_vessels = []

    # Get through child steps if present
    if 'children' in step.properties:
        for child in step.children:
            stir_vessels.extend(get_stir_vessels(child))

    # Non recursive step, add to stirring list if of type CStir
    if isinstance(step, NON_RECURSIVE_ABSTRACT_STEPS):
        if type(step) == CStir:
            stir_vessels.append(step.vessel)

    # Recursive steps
    else:
        # Iterate through each substep of the current step
        for substep in step.steps:
            stir_vessels.extend(get_stir_vessels(substep))

    # Return stirring vessels
    return stir_vessels

#########
# Other #
#########

def add_in_final_shutdown(steps: List[Step]):
    """
    Add Shutdown step to the end of the XDL steps.
    Final step to ensure any hardware is gracefully shutdown.
    """
    steps.append(Shutdown())

def monitor_pressure_monolith(graph: MultiDiGraph, steps: List[Step]):
    """
    Add Monitor pressure steps.
    """
    sensors = []
    for _, node in graph.nodes(data=True):
        if "sensor" in node:
            sensors.append(node['name'])
    for sensor in sensors:
        steps.insert(0,MonitorPressure(vessel=sensor))
    
def start_recording(steps: List[Step]):
    """
    Starts recording.
    """
    steps.insert(0,CStartRecording())
    steps.insert(1,CSetRecordingSpeed(14))