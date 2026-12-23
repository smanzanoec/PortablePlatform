from chempiler import Chempiler
from networkx import MultiDiGraph
from xdl.constants import INERT_GAS_SYNONYMS
from xdl.hardware import Hardware

# Chemputer stack
from xdl.steps import NON_RECURSIVE_ABSTRACT_STEPS, AbstractBaseStep, AbstractStep, Step

from ..constants import CHEMPUTER_VALVE
from ..steps import (
    Add,
    CleanBackbone,
    Dry,
    Filter,
    ResetHandling,
    Separate,
    StartStir,
    StopStir,
)
from ..utils.execution import get_backbone, get_waste_on_valve
from .constants import CLEAN_BACKBONE_STEP_TYPES

# Relative
from .tracking import iter_vessel_contents
from .utils import is_aqueous


def optimize_backbone_cleaning(
    graph: MultiDiGraph, chempiler: Chempiler, steps: list[Step] = None
) -> None:
    """Only clean backbone valves that have been affected by previous
    steps."""

    valves_used = []
    n_clean_backbone_steps = len(
        [step for step in steps if isinstance(step, CLEAN_BACKBONE_STEP_TYPES)]
    )
    ignore_first_and_last = [0, n_clean_backbone_steps - 1]
    i = 0
    for step in steps:
        if isinstance(step, CLEAN_BACKBONE_STEP_TYPES):
            clean_backbone_step = step
            if isinstance(step, ResetHandling):
                clean_backbone_step = step.steps[0]

            if i in ignore_first_and_last:
                i += 1
                continue

            i += 1

            backbone = get_backbone(graph, ordered=True)

            # Find optimum start valve
            for valve in backbone:
                if valve in valves_used or valve == clean_backbone_step.solvent_valve:

                    # Need to check if waste on valve is found so as to support
                    # graphs where not every valve has a waste.
                    waste_on_valve = get_waste_on_valve(graph, valve)
                    if waste_on_valve:
                        clean_backbone_step.near_waste = waste_on_valve
                    break

            # Find optimum end valve
            for valve in reversed(backbone):
                if valve in valves_used or valve == clean_backbone_step.solvent_valve:

                    # Need to check if waste on valve is found so as to support
                    # graphs where not every valve has a waste.
                    waste_on_valve = get_waste_on_valve(graph, valve)
                    if waste_on_valve:
                        clean_backbone_step.far_waste = waste_on_valve
                    break
            valves_used = []

        else:
            valves_used.extend(get_valves_used(graph, chempiler, step))


def get_valves_used(graph: MultiDiGraph, chempiler: Chempiler, step: Step):
    """Get valves used by step."""
    valves_used = []
    if isinstance(step, AbstractBaseStep):

        # Don't include valves used in inert gas transfers
        if step.name == "CMove":
            from_node = graph.nodes[step.from_vessel]
            if "chemical" in from_node:
                if from_node["chemical"] in INERT_GAS_SYNONYMS:
                    return []

        # Get valves from locks
        return [
            item
            for item in step.locks(chempiler)[0]
            if graph.nodes[item]["class"] == CHEMPUTER_VALVE
        ]

    # Get valves from nested steps
    else:
        for substep in step.steps:
            valves_used.extend(get_valves_used(graph, chempiler, substep))

    return list(set(valves_used))


def remove_pointless_backbone_cleaning(steps: list[Step]) -> None:
    """Remove pointless CleanBackbone steps.

    Rules are:

    1) No point cleaning between Filter and Dry steps. 2) No point
    cleaning between consecutive additions of the same         reagent.
    """

    # Set counter
    i = len(steps) - 1

    # Iterate whilst counter > 1
    while i > 0:
        # Get the current step
        step = steps[i]

        # CleanBackbone step
        if isinstance(step, CLEAN_BACKBONE_STEP_TYPES):

            # Get the before and after step
            if i > 0 and i < len(steps) - 1:
                before_step = steps[i - 1]
                after_step = steps[i + 1]

                # Check if it should be removed
                if should_remove_clean_backbone_step(before_step, after_step):
                    # Remove as not needed
                    steps.pop(i)

        # Decrement counter
        i -= 1


def should_remove_clean_backbone_step(before_step: Step, after_step: Step) -> bool:
    """Return True if backbone cleaning is pointless between given two
    steps.

    Args:
        before_step (Step): Step object of first step of pair.
        after_step (Step): Step object of second step of pair.

    Returns:
        bool: True if backbone cleaning is pointless between given two steps,
            otherwise False.
    """
    # Don't clean between filter and subsequent dry.
    if isinstance(before_step, Filter) and isinstance(after_step, Dry):
        return True

    else:
        # If adding same thing twice in a row don't clean in between.
        reagents = []
        for other_step in [before_step, after_step]:
            if isinstance(other_step, Add):
                reagents.append(other_step.reagent)

        if len(reagents) == 2 and len(set(reagents)) == 1:
            return True

    return False


def find_stirring_schedule(step: Step, stirring: list[str]) -> list[str]:
    """Find vessels being stirred after given step.

    Args:
        step (Step): step to find stirring changes in.
        stirring (List[str]): List of vessels being stirred before step.

    Returns:
        List[str]: List of vessels being stirred after step.
    """

    # Stir step, add to stirring list
    if isinstance(step, StartStir):
        stirring.append(step.vessel)

    # StopStip step
    elif isinstance(step, StopStir):
        # Remove stirring vessel from stirring list
        if step.vessel in stirring:
            stirring.remove(step.vessel)

    # Recursive steps
    elif not isinstance(step, NON_RECURSIVE_ABSTRACT_STEPS):
        # Iterate through substeps
        for substep in step.steps:

            # Get the stirring schedule for the stirring list if Abstract
            if isinstance(substep, AbstractStep):
                find_stirring_schedule(substep, stirring)

            # Repeat above actions
            else:
                if isinstance(substep, StartStir):
                    stirring.append(substep.vessel)
                elif isinstance(substep, StopStir):
                    if substep.vessel in stirring:
                        stirring.remove(substep.vessel)

    # Stirring list
    return stirring


def stop_stirring_when_vessels_lose_scope(
    graph_hardware: Hardware, steps: list[Step]
) -> None:
    """Add in CStirringControllerStop steps whenever a vessel that is
    stirring becomes empty."""

    # Lists to store stirring information
    stirring_schedule = []
    stirred_vessels = []
    insertions = []

    # Find stirring state after every step.
    for _, step in enumerate(steps):
        stirred_vessels = find_stirring_schedule(step, stirred_vessels)
        stirring_schedule.append(stirred_vessels)

    # Look for vessels out of scope that need stirring stopped
    for index, step, vessel_contents, _ in iter_vessel_contents(steps, graph_hardware):

        # Iterate through step properties
        for prop, item in step.properties.items():
            # Vessel is present and in stirring schedule, process
            if "vessel" in prop and item in stirring_schedule[index]:
                if item in vessel_contents and not vessel_contents[item].reagents:
                    insertions.append((index + 1, StopStir(vessel=item)))


def remove_pointless_dry_return_to_rt(steps: list[Step]) -> None:
    """If next step is heating to same temp as dry step, dry step
    shouldn't return to RT at end of stpe."""

    # Iterate through all steps
    for i, step in enumerate(steps):

        # Step is a Dry step with temperature set with continue not set
        if isinstance(step, Dry) and step.temp and not step.continue_heatchill:

            # Set continue heatchill if necessary
            if (
                i + 1 < len(steps)
                and "temp" in steps[i + 1].properties
                and step.temp == steps[i + 1].temp
            ):
                step.continue_heatchill = True


def optimize_separation_steps(steps: list[Step]) -> None:
    """Optimise separation steps to reduce risk of backbone
    contamination. The issue this addresses is that if a product is
    extracted into the aqueous phase, but the organic phase ends up in
    the backbone, the product can redissolve in the organic phase when
    transferred out of the separator.

    Rules implemented here:

    If:
    1) to_vessel of one Separate step is the separation_vessel
    2) Next Separate step uses same kind of solvent (organic or aqueous)

    Then:
    the separation step shouldn't remove the dead volume as you
    run the risk of contaminating the backbone, and there is no need to
    remove the dead volume to risk contaminating the product phase as
    more solvent is going to be added anyway in the next step.

    Args:
        steps (List[Step]): List of steps to optimise separation steps in.
            If not given self._xdl.steps used.
    """

    # Iterate through each step
    for index in range(len(steps)):
        step = steps[index]

        # Step is Separate
        if isinstance(step, Separate):

            # Waste vessel or destination vessel are the separation vessel
            if (
                step.waste_phase_to_vessel == step.separation_vessel
                or step.to_vessel == step.separation_vessel
            ):

                # Increment counter
                counter = index + 1
                next_solvent = None

                # Find the next steps
                while counter < len(steps):
                    # Next steps are Separate, set the next solvent to this
                    if isinstance(steps[counter], Separate):
                        next_solvent = steps[counter].solvent
                        break
                    counter += 1

                # Next solvent is the current solvent, dont
                # remove the dead volume
                if next_solvent and is_aqueous(next_solvent) == is_aqueous(
                    step.solvent
                ):
                    step.remove_dead_volume = False


def tidy_up_procedure(
    graph: MultiDiGraph,
    graph_hardware: Hardware,
    chempiler: Chempiler,
    steps: list[Step],
) -> None:
    """Remove steps that are pointless and optimise procedure."""

    stop_stirring_when_vessels_lose_scope(graph_hardware, steps)
    remove_pointless_backbone_cleaning(steps)

    # If any CleanBackbone steps
    if any(isinstance(step, CleanBackbone) for step in steps):
        optimize_backbone_cleaning(graph, chempiler, steps)
