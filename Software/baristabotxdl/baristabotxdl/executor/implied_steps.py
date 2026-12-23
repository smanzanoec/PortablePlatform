# XDL
from xdl.steps import NON_RECURSIVE_ABSTRACT_STEPS, Step

from ..constants import DEFAULT_STIR_SPEED

# Relative
from ..steps import (
    CSetRecordingSpeed,
    CStartRecording,
    CStartSensors,
    SetStirRate,
    Shutdown,
    StartStir,
)


def set_all_stir_speeds(steps: list[Step]) -> None:
    """Set stir RPM to default at start of procedure for all stirrers
    used in procedure."""

    # List for stirring vessels
    stir_vessels = []

    # Iterate through steps and get stirring vessels
    for step in steps:
        stir_vessels.extend(get_stir_vessels(step))

    # Add CSetStirRate step for each vessel
    for vessel in sorted(set(stir_vessels)):
        steps.insert(0, SetStirRate(vessel, DEFAULT_STIR_SPEED))


def get_stir_vessels(step: Step):
    """Get vessels being stirred using CStirringControllerStart in
    substeps of given step.

    Args:
        step (Step): Step to find vessels being stirred.

    Returns:
        List[str]: List of vessels being stirred in given step.
    """

    # List to hold stirring vessels
    stir_vessels = []

    # Get through child steps if present
    if "children" in step.properties:
        for child in step.children:
            stir_vessels.extend(get_stir_vessels(child))

    # Non recursive step, add to stirring list if of type StartStir
    if isinstance(step, NON_RECURSIVE_ABSTRACT_STEPS):
        if isinstance(step, StartStir):
            stir_vessels.append(step.vessel)

    # Recursive steps
    else:
        # Iterate through each substep of the current step
        for substep in step.steps:
            stir_vessels.extend(get_stir_vessels(substep))

    # Return stirring vessels
    return stir_vessels


#################
# Initial steps #
#################


def start_recording(steps: list[Step]):
    """Starts recording."""
    steps.insert(0, CStartRecording())
    steps.insert(1, CSetRecordingSpeed(14))


def start_sensors(steps: list[Step]):
    """Starts sensors threads."""
    steps.insert(0, CStartSensors())


#################
#  Final steps  #
#################


def add_in_final_shutdown(steps: list[Step]):
    """Add Shutdown step to the end of the XDL steps.

    Final step to ensure any hardware is gracefully shutdown.
    """
    steps.append(Shutdown())
