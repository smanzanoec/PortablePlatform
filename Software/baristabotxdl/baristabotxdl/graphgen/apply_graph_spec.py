"""
.. module:: graphgen.apply_graph_spec
    :platform: Unix, Windows
    :synopsis: Takes the spec of what the graph should ne like and alters
                the template grpah accordingly

"""

from ChemputerAPI import ChemputerFlask
from networkx import MultiDiGraph

# XDL
from xdl.constants import INERT_GAS_SYNONYMS

from baristabotxdl.graphgen.constants import DEFAULT_REAGENT_FLASK_VOLUME, GRIDSIZE
from baristabotxdl.graphgen.optimize_graph import get_optimal_arrangement
from baristabotxdl.graphgen.utils import get_new_edge_id, get_new_node_id

# Internal
from baristabotxdl.utils.execution import get_backbone, graph_flasks


def apply_spec_to_template(xdl_obj, graph_spec: dict, graph: MultiDiGraph) -> dict:
    """Apply the given graph specification to the template graph.

    Args:
        xdl_obj (XDL): XDL object
        graph_spec (Dict): Graph specification
        graph (MultiDiGraph): Graph to check

    Returns:
        Dict: Graph with applied spec
    """

    apply_reagent_flasks(
        xdl_obj, graph, graph_spec["reagents"], graph_spec["cartridges"]
    )

    return graph


def get_used_node_positions(graph: MultiDiGraph) -> list[str]:
    """Obtain a list of positions used by nodes in the graph.

    Args:
        graph (MultiDiGraph): Graph to modify

    Returns:
        List[str]: List of used positions by nodes
    """
    used_pos = []
    for _, data in graph.nodes(data=True):
        used_pos.append((data["x"], data["y"]))
    return used_pos


def get_flask_position(graph: MultiDiGraph, valve: str, port: str):
    """Get flask position based on the valve and port it is attached to.

    Args:
        graph(MultiDiGraph): Graph to modify

    Returns:
        Tuple[List(int,int)]: x and y positions
    """
    used_pos = get_used_node_positions(graph)

    # Get the valve's X and Y coords
    valve_x = graph.nodes[valve]["x"]
    valve_y = graph.nodes[valve]["y"]
    offset = GRIDSIZE
    possible_pos = [
        (valve_x - offset, valve_y - offset),
        (valve_x - offset, valve_y + offset),
        (valve_x, valve_y + 2 * offset),
        (valve_x + offset, valve_y + offset),
        (valve_x + offset, valve_y - offset),
        (valve_x - offset, valve_y),
        (valve_x + offset, valve_y),
    ]
    if valve_y == 120:
        possible_pos = [
            (valve_x + offset * 3, valve_y - offset * 3),
            (valve_x + offset * 2, valve_y - offset * 3),
            (valve_x + offset, valve_y - offset * 3),
            (valve_x, valve_y - offset * 3),
            (valve_x - offset, valve_y - offset * 3),
            (valve_x - offset * 2, valve_y - offset * 3),
            (valve_x - offset * 3, valve_y - offset * 3),
        ]
    if valve_y == 440:
        possible_pos = [
            (valve_x + offset * 3, valve_y + offset * 3),
            (valve_x + offset * 2, valve_y + offset * 3),
            (valve_x + offset, valve_y + offset * 3),
            (valve_x, valve_y + offset * 3),
            (valve_x - offset, valve_y + offset * 3),
            (valve_x - offset * 2, valve_y + offset * 3),
            (valve_x - offset * 3, valve_y + offset * 3),
        ]

    # Try to return position that matches actual setup of valve, so going
    # anticlockwise from NW to SE through ports 2, 3, 4 and 5.
    if str(port) == "2" and possible_pos[0] not in used_pos:
        return possible_pos[0]

    if str(port) == "3" and possible_pos[1] not in used_pos:
        return possible_pos[1]

    elif str(port) == "4" and possible_pos[2] not in used_pos:
        return possible_pos[2]

    elif str(port) == "5" and possible_pos[3] not in used_pos:
        return possible_pos[3]

    # If ideal position for port already used, just return available position.
    for pos in possible_pos:
        # Position unused, return
        if pos not in used_pos:
            return pos

    # Return default
    return (0, 0)


def apply_reagent_flasks(xdl_obj, graph, reagent_spec, cartridges):
    """Get reagents position based on the valve and port it is attached
    to.

    Args:
        graph(MultiDiGraph): Graph to modify
    """
    flasks = {}
    inert_gas_flask = None
    inert_gas = None

    # Add inert gas flasks
    for node, data in graph_flasks(graph, data=True):
        if data["chemical"] in INERT_GAS_SYNONYMS:
            inert_gas_flask = node
            inert_gas = data["chemical"]

    # Add extra reagent flasks needed
    for reagent in reagent_spec:
        flasks[reagent] = f"{reagent}"
    flask_reagent_dict = {v: k for k, v in flasks.items()}
    if inert_gas_flask:
        flask_reagent_dict[inert_gas_flask] = inert_gas

    # Get optimal arrangement of flasks
    optimal_arrangement = get_optimal_arrangement(xdl_obj, graph, flasks, cartridges)

    # Get backbone in order
    backbone = get_backbone(graph, ordered=True)

    for flask_name, position in optimal_arrangement.items():
        backbone_index, port = position
        valve = backbone[backbone_index]
        add_reagent_flask(
            graph, valve, port, flask_name, flask_reagent_dict[flask_name]
        )
        add_reagent_flask_edge(
            graph,
            valve,
            flask_name,
            port,
        )


def add_reagent_flask(graph, valve, port, node_name, reagent):
    """Adds the appropriate edges to the new flask node in the graph.

    Args:
        graph (dict): Graph to modify
        valve (str): Valve to attach to new flask
        port (str): Port
        node_name (str): name
        reagent (str): reagent to be added
    """
    # Get position
    x_coordinates, y_coordinates = get_flask_position(graph, valve, port)

    # Creat object
    obj = ChemputerFlask(
        name=node_name,
        current_volume=0,
        max_volume=DEFAULT_REAGENT_FLASK_VOLUME,
    )
    # Add graphs
    graph.add_node(
        node_name,
        **{
            "type": "flask",
            "x": x_coordinates,
            "y": y_coordinates,
            "max_volume": DEFAULT_REAGENT_FLASK_VOLUME,
            "current_volume": 0,
            "class": "ChemputerFlask",
            "obj": obj,
            "chemical": reagent,
            "name": node_name,
            "label": node_name,
            "id": node_name,
            "internalId": get_new_node_id(graph),
        },
    )


def add_reagent_flask_edge(graph: dict, valve: str, flask: str, valve_port: str):
    """Adds the appropriate edges to the new flask node in the graph.

    Args:
        graph (dict): Grpah to modify
        valve (str): Valve to attach to new flask
        flask (str): New reagent flask
        valve_port (str): Port to attach the flask to
    """
    valve_id = graph.nodes[valve]["internalId"]
    flask_id = graph.nodes[flask]["internalId"]
    graph.add_edge(
        flask,
        valve,
        **{
            "port": f"(0,{valve_port})",
            "source": flask,
            "target": valve,
            "sourceInternal": flask_id,
            "targetInternal": valve_id,
            "id": get_new_edge_id(graph),
        },
    )
