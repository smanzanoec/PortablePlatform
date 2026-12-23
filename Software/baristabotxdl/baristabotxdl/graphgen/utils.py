"""
.. module:: graphgen.utils
    :platform: Unix, Windows
    :synopsis: Utilities for the graphgen module

"""

from typing import Optional

from networkx import MultiDiGraph

from baristabotxdl.utils.execution import get_backbone


def get_backbone_valve(graph: MultiDiGraph, node: str) -> Optional[str]:
    """Gets a valve that is apart of the backbone.

    Args:
        graph (networkx.MultiDiGraph): Graph to check
        node (str): Node to fetch the valve from

    Returns:
        Optional[str]: Target valve
    """
    for neighbor in graph.undirected_neighbors(node):
        if graph.nodes[neighbor]["class"] == "ChemputerTricontC3000":
            return neighbor
    return None


def get_valve_unused_ports(graph: MultiDiGraph, valve: str) -> list[str]:
    """Get all unused ports on a valve.

    Args:
        graph (networkx.MultiDiGraph): Graph to search
        valve (str): Valve to find unused ports

    Returns:
        List[str]: List of unused port
    """

    used_ports = []

    # Iterate through all graph edges
    for src, dest, data in graph.edges(data=True):
        # Src is target valve
        if src == valve:
            # Get all ports and add src to used
            src_port = data["port"][0]
            used_ports.append(src_port)

        # Dest is target valve
        elif dest == valve:
            # Get all ports and add dest to used
            dest_port = data["port"][1]
            used_ports.append(dest_port)

    # Return list of ports that are not in the used port list
    return [str(i) for i in range(1, 7) if str(i) not in used_ports]


def get_new_edge_id(graph: MultiDiGraph) -> int:
    """Get a new ID number for an edge.

    Args:
        graph (networkx.MultiDiGraph): Graph to search

    Returns:
        int: New graph ID
    """

    # Hold all used ID numbers
    used_edge_ids = []

    # Iterate through all graph edges
    for _, _, data in graph.edges(data=True):
        # Add any ID present
        used_edge_ids.append(data["id"])

    # Increment counter until new ID reached
    i = 0
    while i in used_edge_ids:
        i += 1

    # Return new ID
    return i


def get_new_node_id(graph: MultiDiGraph) -> int:
    """Get a new ID for a graph node.

    Args:
        graph (networkx.MultiDiGraph): Graph to search

    Returns:
        int: New node ID
    """

    # List to hold all previously seen node IDs
    used_node_ids = []

    # Iterate through all nodes
    for _, data in graph.nodes(data=True):
        # Get all used IDs
        used_node_ids.append(data["internalId"])

    # Increment counter until new ID reached
    i = 0
    while i in used_node_ids:
        i += 1

    # Return new ID
    return i


def get_nearest_unused_ports(
    graph: MultiDiGraph, valve: str, avoid: Optional[list[str]] = None
) -> tuple[str, list[str]]:
    """Gets the nearest unused ports to a valve.

    Args:
        graph (MultiDiGraph): Graph to search
        valve (str): Target valve to find ports
        avoid (Optional[List[str]], optional): Nodes to avoid. Defaults to [].

    Returns:
        Tuple[str, List[str]]: Valve name and unused ports
    """
    # Initialize avoid to an empty list if it's None
    if avoid is None:
        avoid = []
    # Get all unused ports and backbone valves
    unused_ports = get_valve_unused_ports(graph, valve)
    backbone_valves = get_backbone(graph)

    # Have no unused ports
    if not unused_ports:
        # Iterate through all neighbors of the valve
        for neighbor in graph.undirected_neighbors(valve):
            # neighbor is in the backbone and not to be avoided
            if neighbor in backbone_valves and neighbor not in avoid:
                # Get it's unused ports
                unused_ports = get_valve_unused_ports(graph, neighbor)

                # Unused ports, set valve to neighbor
                if unused_ports:
                    valve = neighbor
                    break

    # No unused ports
    if not unused_ports:
        # Iterate through all backbone valves
        for backbone_valve in backbone_valves:
            # Valve is not to be avoided
            if backbone_valve not in avoid:
                # Get unused ports
                unused_ports = get_valve_unused_ports(graph, backbone_valve)

                # Unused ports are found, set valve to backbone valves
                if unused_ports:
                    valve = backbone_valve
                    break

    # Return valve and unused ports
    return valve, unused_ports


def get_manifold_unused_ports(graph: MultiDiGraph) -> list[str]:
    """Gets the unused ports in the Pneumatic Manifold.

    Args:
        graph (networkx.MultiDiGraph): Graph to search

    Returns:
        List[str]: unused ports
    """
    # Initialize dictionary for unused ports
    used_ports = []

    for src, _, data in graph.edges(data=True):
        if graph.nodes[src]["class"] == "BaristaBotPneumaticController":
            src_port = data["port"][1]
            used_ports.append(str(src_port))

    # Return a list unused ports
    return [str(i) for i in range(1, 10) if str(i) not in used_ports]
