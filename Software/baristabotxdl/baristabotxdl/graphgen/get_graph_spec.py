from ..steps import Add
from ..cartgen import CartridgeGenerator


def get_graph_spec(xdl_obj, graph=None):
    graph_spec = {
        'reagents': get_flask_reagents(xdl_obj.steps),
        'cartridges': get_cartridges(xdl_obj),
    }
    return graph_spec

def get_flask_reagents(xdl_obj):
    """Get all flask reagents from XDL steps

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
        if type(step) == Add and step.volume is not None:
            reagents.append(step.reagent)

        # Properties contain a solvent and solvent is defined in the step
        elif 'solvent' in step.properties and step.solvent:
            reagents.append(step.solvent)

        # Eluting solvent is in the step properties and is defined in the step
        elif 'eluting_solvent' in step.properties and step.eluting_solvent:
            reagents.append(step.eluting_solvent)

        elif 'children' in step.properties:
            reagents.extend(get_flask_reagents(step.children))

    # Sorted, unique list of all reagents
    return sorted(list(set(reagents)))

def get_cartridges(xdl_obj):
    """Get all reactionware needed for the synthesis

    Args:
        xdl_obj (XDL): XDL object

    Returns:
        List[str]: List of all reagens from flasks
    """
    # Instantiate the generator
    generator = CartridgeGenerator(xdl_obj)
    # Get cartridges
    cartridges = generator._generate_templates()
    # Convert to list
    monolith = list(cartridges)
    # Send collector to end
    monolith.sort(key = 'collector'.__eq__)

    return monolith

