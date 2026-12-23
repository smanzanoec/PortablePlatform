"""
.. module:: graphgen.get_graph_spec
    :platforms: Unix, Windows
    :synopsis: Loads the graph specification to populate/edit the template

"""

import copy
from typing import Any

from baristabotxdl.cartgen import CartridgeGenerator
from baristabotxdl.steps import Add, Separate


def get_graph_spec(xdl_obj, graph=None):
    graph_spec = {
        "reagents": get_flask_reagents(xdl_obj.steps),
        "cartridges": get_cartridges(xdl_obj),
        # 'buffer_flasks': get_buffer_flasks(xdl_obj, graph),
    }
    return graph_spec


def get_flask_reagents(xdl_obj):
    """Get all flask reagents from XDL steps.

    Args:
        xdl_obj (XDL): XDL object

    Returns:
        List[str]: List of all reagens from flasks
    """

    # List to store reagents
    reagents = []

    # Iterate through all XDL steps
    for step in xdl_obj:
        # Add step with a defined volume
        if isinstance(step, Add) and step.volume is not None:
            reagents.append(step.reagent)

        # Properties contain a solvent and solvent is defined in the step
        elif "solvent" in step.properties and step.solvent:
            reagents.append(step.solvent)

        # Eluting solvent is in the step properties and is defined in the step
        elif "eluting_solvent" in step.properties and step.eluting_solvent:
            reagents.append(step.eluting_solvent)

        elif "children" in step.properties:
            reagents.extend(get_flask_reagents(step.children))

    # Sorted, unique list of all reagents
    return sorted(set(reagents))


def get_cartridges(xdl_obj):
    """Get all reactionware needed for the synthesis.

    Args:
        xdl_obj (XDL): XDL object

    Returns:
        List[str]: List of all reagens from flasks
    """
    return

    # Instantiate the generator
    generator = CartridgeGenerator(xdl_obj)
    # Get cartridges
    cartridges = generator._generate_templates()
    # Convert to list
    monolith = list(cartridges)
    # Send collector to end
    monolith.sort(key="collector".__eq__)

    return monolith


def get_buffer_flasks(xdl_obj, graph) -> list[dict[str, Any]]:
    """Get all buffer flask related information from the XDL steps.

    Args:
        xdl_obj (XDL): XDL object

    Returns:
        List[Dict[str, Any]]: List of buffer flasks and related information.
    """

    # List to store all buffer flask info
    # Initialise with flasks declared in Hardware section
    buffer_flasks = [
        {
            "n_required": 1,
            "connected_node": None,
        }
        for component in xdl_obj.hardware
        if component.component_type == "flask"
    ]

    # Iterate through all XDL steps
    for step in xdl_obj.steps:

        # Step is a FilterThrough and from_vessel is the same as to_vessel
        if isinstance(step, Separate):
            # This is a nasty hack to deal with the fact that Separate
            # buffer_flasks_required is prone to changing during compilation.
            # This is because during on_prepare_for_execution, if the
            # solvent_volume is greater than the separator max volume, the
            # separation is split into multiple smaller separations. To
            # anticipate this, look at the separator max volume here to see how
            # many buffer flasks will be required.
            # Update: Splitting of separations has been deprecated, because it
            # led to other issues. Instead, a sanitycheck has been put in place
            # to ensure that the solven volume does not exceed the maximum
            # separator volume.
            if graph:
                step_copy = copy.deepcopy(step)
                n_required = step_copy.buffer_flasks_required

            else:
                n_required = step.buffer_flasks_required

            if n_required:
                buffer_flasks.append(
                    {
                        "n_required": n_required,
                        "connected_node": step.separation_vessel,
                    }
                )

    # All buffer flask information
    return buffer_flasks
