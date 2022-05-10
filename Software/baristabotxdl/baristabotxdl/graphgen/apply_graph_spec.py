from baristabotxdl.graphgen.optimize_graph import get_optimal_arrangement
from typing import List, Dict
from networkx import MultiDiGraph
from xdl.utils.graph import undirected_neighbors
from .constants import DEFAULT_REAGENT_FLASK_VOLUME, GRIDSIZE

from xdl.constants import INERT_GAS_SYNONYMS
from .utils import (
    get_valve_unused_ports,
    get_new_edge_id,
    get_new_node_id,
    get_manifold_unused_ports
)
from .optimize_graph import get_optimal_arrangement

from ..utils.execution import (
    get_backbone, graph_valves, get_unused_valve_port)

def apply_spec_to_template(xdl_obj, graph_spec, graph: MultiDiGraph) -> Dict:
    """Apply the given graph specification to the template graph

    Args:
        xdl_obj (XDL): XDL object
        graph_spec (Dict): Graph specification
        graph (Dict): Graph to check

    Returns:
        Dict: Graph with applied spec
    """

    apply_cartridge(graph, graph_spec['cartridges'])
    apply_reagent_flasks(xdl_obj,graph, graph_spec['reagents'], graph_spec['cartridges'])
    
    return graph

def get_used_node_positions(graph: MultiDiGraph) -> List[str]:
    """Obtain a list of positions used by nodes in the graph

    Args:
        graph (MultiDiGraph): Graph to modify

    Returns:
        List[str]: List of used positions by nodes
    """
    used_pos = []
    for _, data in graph.nodes(data=True):
        used_pos.append((data['x'], data['y']))
    return used_pos

def get_flask_position(graph:MultiDiGraph, valve:str, port):
    """Get flask position based on the valve and port it is attached to.
    
    Args:
        graph(MultiDiGraph): Graph to modify

    Returns:
        Tuple[List(int,int)]: x and y positions
    """
    used_pos = get_used_node_positions(graph)

    # Get the valve's X and Y coords
    valve_x = graph.nodes[valve]['x']
    valve_y = graph.nodes[valve]['y']
    offset = GRIDSIZE
    if valve_y == 120:
        possible_pos = [
            (valve_x + offset*3, valve_y - offset*3),
            (valve_x + offset*2, valve_y - offset*3),
            (valve_x + offset, valve_y - offset*3),
            (valve_x, valve_y - offset*3),
            (valve_x - offset, valve_y - offset*3),
            (valve_x - offset*2, valve_y - offset*3),
            (valve_x - offset*3, valve_y - offset*3),
        ]
    if valve_y == 440:
        possible_pos = [
            (valve_x + offset*3, valve_y + offset*3),
            (valve_x + offset*2, valve_y + offset*3),
            (valve_x + offset, valve_y + offset*3),
            (valve_x, valve_y + offset*3),
            (valve_x - offset, valve_y + offset*3),
            (valve_x - offset*2, valve_y + offset*3),
            (valve_x - offset*3, valve_y + offset*3),
        ]
    
    # Try to return position that matches actual setup of valve, so going
    # anticlockwise from NW to SE through ports 2, 3, 4 and 5.
    if str(port) == '2' and possible_pos[0] not in used_pos:
        return possible_pos[0]

    if str(port) == '3' and possible_pos[1] not in used_pos:
        return possible_pos[1]

    elif str(port) == '4' and possible_pos[2] not in used_pos:
        return possible_pos[2]

    elif str(port) == '5' and possible_pos[3] not in used_pos:
        return possible_pos[3]

    # If ideal position for port already used, just return available position.
    for pos in possible_pos:
        # Position unused, return
        if pos not in used_pos:
            return pos

    # Return default
    return (0, 0)

def apply_reagent_flasks(
        xdl_obj, graph, reagent_spec, cartridges):
    """Get reagents position based on the valve and port it is attached to.
    
    Args:
        graph(MultiDiGraph): Graph to modify
    """
    flasks = {}

    # Add extra reagent flasks needed
    for reagent in reagent_spec:
        flasks[reagent] = f'{reagent}'
    
    # TODO not sure why is this neccesary
    flask_reagent_dict = {v: k for k, v in flasks.items()}
    
    # Get optimal arrangement of flasks
    optimal_arrangement = get_optimal_arrangement(
        xdl_obj, graph, flasks, cartridges)
    
    # Get backbone in order
    backbone = get_backbone(graph, ordered=True)

    for flask_name, position in optimal_arrangement.items():
        # Skip cartridges
        if '-cartridge-' in flask_name:
            continue

        backbone_index, port = position
        valve = backbone[backbone_index]
        add_reagent_flask(
            graph,
            valve,
            port,
            flask_name,
            flask_reagent_dict[flask_name]
        )
        add_reagent_flask_edge(
            graph,
            valve,
            flask_name,
            port,
        )

    # for reagent in reagent_spec:
    #     flask_name = f'{reagent}'
    #     available_valves = graph_valves(graph)
    #     for valve in available_valves:
    #         unused_ports = get_valve_unused_ports(graph, valve)
    #         if unused_ports:
    #             add_reagent_flask(graph, valve, flask_name, reagent)
    #             add_reagent_flask_edge(
    #                 graph, valve, flask_name, unused_ports[0])
    #             break

def add_reagent_flask(graph, valve, port, node_name, reagent):
    x, y = get_flask_position(graph, valve, port)
    graph.add_node(node_name, **{
        'type': 'flask',
        'x': x,
        'y': y,
        'max_volume': DEFAULT_REAGENT_FLASK_VOLUME,
        'current_volume': 0,
        'class': 'ChemputerFlask',
        'chemical': reagent,
        'name': node_name,
        'label': node_name,
        'id': node_name,
        'internalId': get_new_node_id(graph)
    })

def add_reagent_flask_edge(graph, valve, flask, valve_port):
    valve_id = graph.nodes[valve]['internalId']
    flask_id = graph.nodes[flask]['internalId']
    graph.add_edge(flask, valve, **{
        'port': f'(0,{valve_port})',
        'source': flask,
        'target': valve,
        'sourceInternal': flask_id,
        'targetInternal': valve_id,
        'id': get_new_edge_id(graph),
    })

def get_cartridge_node_position(graph):
    """Returns possible position for reactionware modules

    Args: graph(MultiDigraph): graph to be used

    Returns: pos(Tuple): x, y position
    """
    # Intanstiate used positions
    used_positions = []
    
    # Iterate thorugh graph and get all positions taken
    for _, data in graph.nodes(data=True):
        used_positions.append((data['x'], data['y']))
    
    # Get space where cartrdiges will go
    from_x = graph.nodes["Manifold"]['x']
    from_y = graph.nodes["Manifold"]['y']
    to_x = graph.nodes["hotplate"]['x']
    to_y = graph.nodes["hotplate"]['y']
    
    # Middle point between pneumatic 
    dist_y = (from_y - to_y)/2

    # Final position
    pos = (from_x - 80, from_y - dist_y)
    
    # If position taken move right 80
    while pos in used_positions:
        pos = (pos[0] + 80, pos[1])
    return pos

def apply_cartridge(graph, cartridge_spec):
    """
    Args
        Graph(MultiDiGraph): graph to modify
        cartridge_spec:
    """
    # Make in edge for triconts
    available_valves = get_backbone(graph, ordered=True)
    
    cart_list=[]
    
    for cartridge in cartridge_spec:
        cart_list.append(cartridge)

    for cartridge in cart_list:
        cartridge_node_name = cartridge
        cartridge_internal_id = get_new_node_id(graph)

        # Make in edge for Manifold
        unused_ports = get_manifold_unused_ports(graph)        
        
        in_edge_manifold_data = {
            'id': get_new_edge_id(graph),
            'port': f"({unused_ports[0]},in)",
            'source': "Manifold",
            'target': cartridge_node_name,
            'sourceInternal': graph.nodes["Manifold"]['internalId'],
            'targetInternal': cartridge_internal_id,
        }

        for valve in available_valves.copy():
            unused_ports = get_valve_unused_ports(graph, valve)
            if unused_ports:
                in_edge_triconts_data = {
                'id': get_new_edge_id(graph),
                'port': [f"{unused_ports[0]}","in"],
                'source': valve,
                'target': cartridge_node_name,
                'sourceInternal': graph.nodes[valve]['internalId'],
                'targetInternal': cartridge_internal_id,
                }
                available_valves.remove(valve)
                break

        # Make in edge for hotplate
        in_edge_hotplate_data = {
            'id': get_new_edge_id(graph),
            'port': f"(,)",
            'source': "hotplate",
            'target': cartridge_node_name,
            'sourceInternal': graph.nodes["hotplate"]['internalId'],
            'targetInternal': cartridge_internal_id,
        }

        x, y = get_cartridge_node_position(graph)
        node_data = {
            'x': x,
            'y': y,
            'id': cartridge_node_name,
            'label': cartridge_node_name,
            'name': cartridge_node_name,
            'type': 'reactor',
            'class': 'Reactionware',
            'internalId': cartridge_internal_id,
        }

        graph.add_node(cartridge_node_name, **node_data)
        graph.add_edge("Manifold", cartridge_node_name, **in_edge_manifold_data)
        graph.add_edge(valve, cartridge_node_name, **in_edge_triconts_data)
        graph.add_edge("hotplate", cartridge_node_name, **in_edge_hotplate_data)
            
    for cartridge in cart_list[:-1]:
        cartridge_node_name = cartridge
        cartridge_next_node_name = cart_list[cart_list.index(cartridge)+1]
        
        # Make out edge to different reactionware
        out_edge_data = {
            'id': None,
            'port': f"(,)",
            'source': cartridge_node_name,
            'target': cartridge_next_node_name,
            'sourceInternal': graph.nodes[cartridge_node_name]['internalId'],
            'targetInternal': graph.nodes[cartridge_next_node_name]['internalId'],
        }
        out_edge_data['id'] = get_new_edge_id(graph)
        graph.add_edge(cartridge_node_name, cartridge_next_node_name, **out_edge_data)
