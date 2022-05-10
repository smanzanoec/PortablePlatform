from typing import List, Union
from networkx import MultiDiGraph

# XDL
from xdl.steps import Step, NON_RECURSIVE_ABSTRACT_STEPS

# Relative
from .errors import XDLInvalidPortError
from ..constants import VALID_PORTS
from ..steps import SeparateReactionware

###################
# Port Validation #
###################

def validate_ports(graph: MultiDiGraph, steps: List[Step] = None):
    """Validates the ports in each step of the XDL

    Args:
        steps (List[Step], optional): List of XDL steps. Defaults to None.
    """
    # Iterate through each XDL step
    for step in steps:
        # Validate the ports in each step
        validate_ports_step(graph, step)

def validate_ports_step(graph, step: Step):
    """Validates the ports on a XDL step.
    Ports being the Chemputer ports used for transfer of material.

    Args:
        step (Step): XDL Step to validate ports for
    """

    # Iterate through list of vessel names and valid ports for the vessel
    for vessel_keyword, port_keyword in [
        ('from_vessel', 'from_port'),
        ('to_vessel', 'to_port'),
        ('vessel', 'port'),
    ]:
        # Vessel type is in the step properties
        if vessel_keyword in step.properties:
            # Port type is present in the step properties
            if port_keyword in step.properties:
                # If the port is not null, validate the port
                if step.properties[port_keyword] is not None:
                    validate_port(
                        step.properties[vessel_keyword],
                        graph.nodes[
                            step.properties[vessel_keyword]]['class'],
                        step.properties[port_keyword]
                    )

    # If the step is not a Non-Recursive step, validate the steps of
    # each substep in this current step
    if not isinstance(step, NON_RECURSIVE_ABSTRACT_STEPS):
        for substep in step.steps:
            validate_ports_step(graph, substep)

def validate_port(vessel: str, vessel_class: str, port: Union[str, int]):
    """Validates the ports for a given vessel.
    Checks that ports supplied match those of the vessel's class type

    Args:
        vessel (str): Name of the vessel
        vessel_class (str): Type of vessel
        port (Union[str, int]): Ports supplied for the given vessel

    Raises:
        XDLInvalidPortError: Ports are invalid for vessel type
    """

    # Check the ports are valid for the given vessel
    try:
        assert str(port) in VALID_PORTS[vessel_class]

    # Ports are not valid, raise error
    except AssertionError:
        raise XDLInvalidPortError(vessel, vessel_class, port)

