import networkx as nx
from typing import List, Tuple, Dict, Union, Optional
from networkx import MultiDiGraph, NetworkXNoPath
from networkx.algorithms import shortest_path_length, all_simple_paths
from xdl.utils.graph import undirected_neighbors
from xdl.constants import INERT_GAS_SYNONYMS, AIR
from xdl.errors import XDLError
from ..constants import (
    CHEMPUTER_FLASK,
    CHEMPUTER_WASTE,
    CHEMPUTER_CARTRIDGE, 
    NUCLEOBASES,
    STIRRER_CLASSES,
    HEATER_CLASSES,
    CHILLER_CLASSES,
    FILTER_CLASSES,
    REACTOR_CLASSES,
    SEPARATOR_CLASSES,
    FLASK_CLASSES,
    PEPTIDE_DEFAULT_TEMP,
    PEPTIDE_DEFAULT_TIME,
)
from chempiler import Chempiler
import ChemputerAPI
import commanduinolabware
import appdirs

def get_unused_valve_port(graph, valve_node):
    used_ports = []
    # Get connected valve positions.
    for _, _, edge_data in graph.in_edges(valve_node, data=True):
        if 'port' in edge_data:
            used_ports.append(int(edge_data['port'][1]))

    for _, _, edge_data in graph.out_edges(valve_node, data=True):
        if 'port' in edge_data:
            used_ports.append(int(edge_data['port'][0]))

    # Return first found unconnected valve positions.
    for i in range(-1, 6):  # Possible valve ports are -1, 0, 1, 2, 3, 4, 5.
        if i not in used_ports:
            return i
    return None

def get_pneumatic_controller(
    graph: MultiDiGraph,
    vessel: Optional[str] = None,
    port: Optional[str] = None
    ) -> Tuple[str, int]:
    """Given vessel, return pneumatic controller node that is a direct neighbour
    of the vessel in the graph, with the pneumatic controller channel number.

    Args:
        vessel (str): Vessel to find attached pneumatic controller
        graph (MultiDiGraph): Graph containing vessel

    Returns:
        Tuple[str, int]: (pneumatic_controller_node, pneumatic_controller_port)
    """
    if not vessel:
        for node in graph.nodes:
            if graph.nodes[node]['class'] == 'PneumaticController':
                manifold_name = node
                return manifold_name, None
    
    for src_node, _, info in graph.in_edges(vessel, data=True):
        if graph.nodes[src_node]['class'] == 'PneumaticController':
            if port is None:
                port = info['port'][0]
                manifold_name = src_node
                return manifold_name, port
    
            else:
                return None, port
    
def get_heater_chiller(graph, node):
    heater, chiller = None, None
    neighbors = undirected_neighbors(graph, node)
    for neighbor in neighbors:
        if graph.nodes[neighbor]['class'] in HEATER_CLASSES:
            heater = neighbor
        elif graph.nodes[neighbor]['class'] in CHILLER_CLASSES:
            chiller = neighbor
    return heater, chiller

def get_nearest_node(
    graph: MultiDiGraph,
    src: str,
    target_vessel_class: str,
    src_port: Optional[str] = None,
) -> str:
    """Gets the nearest node from the src of target vessel class

    Args:
        graph (MultiDiGraph): Graph to check
        src (str): Node to check
        target_vessel_class (str): Node class to search for
        src_port (Optional[str]): Optional src port to use when calculating
            shortest paths.

    Raises:
        NetworkXNoPath: Cannot find a path between nodes

    Returns:
        str: Nearest node of vessel class
    """
    # Make graph undirected so actual closest waste vessels are found, not
    # closest in liquid flow path. As long as vessels are all attached to a
    # valve which is attached to a waste vessel this should be fine.
    target_vessels = [
        node for node in graph.nodes()
        if (graph.nodes[node]['class']
            == target_vessel_class)
    ]

    # Make shortest lenght huge on purpose
    shortest_path_found = 100000
    closest_target_vessel = None

    # Go through each target vessel
    for target_vessel in target_vessels:
        try:
            # Port not given, just use shortest path length
            if src_port is None:
                # Calculate shortest path
                shortest_path_to_target_vessel = shortest_path_length(
                graph, source=src, target=target_vessel)
            
            # Src port specified, filter out paths with invalid ports before
            # looking for shortest path length.
            else:
                # Get all paths
                paths = list(all_simple_paths(
                    graph, source=src, target=target_vessel))

                # Get valid first edges in path
                valid_first_edges = []
                for edge_src, edge_dest, data in graph.edges(data=True):
                    if edge_src == src and data['port'][0] == src_port:
                        valid_first_edges.append((edge_src, edge_dest))

                # Filter out paths with invalid src ports
                for i in reversed(range(len(paths))):
                    path = paths[i]
                    if (path[0], path[1]) not in valid_first_edges:
                        paths.pop(i)

                # Get shortest path with valid ports
                if paths:
                    shortest_path_to_target_vessel = min(
                        [len(path) for path in paths])
            
            # Shortest so far, set target vessel to node
            if shortest_path_to_target_vessel < shortest_path_found:
                shortest_path_found = shortest_path_to_target_vessel
                closest_target_vessel = target_vessel
        
        except NetworkXNoPath:
            pass

    return closest_target_vessel

def get_vessel_stirrer(graph: MultiDiGraph, vessel: str) -> Optional[str]:
    """Get any stirrer attached to given vessel
    Heaters can be stirrers in the case of stirrer hot plates

    Args:
        graph (MultiDiGraph): Graph to search
        vessel (str): Vessel to check

    Returns:
        Optional[str]: Stirrer node, none if not found
    """

    stirrer_neighbors, heater_neighbors = [], []
    stirrer = None
    
    # Iterate through each neighbor node of the vessel
    for neighbor, data in undirected_neighbors(graph, vessel, data=True):
        # Found a stirrer
        if data['class'] in STIRRER_CLASSES:
            stirrer_neighbors.append(neighbor)
        # Found a heater
        elif data['class'] in HEATER_CLASSES:
            heater_neighbors.append(neighbor)
    
    # Return first stirrer found
    if stirrer_neighbors:
        return stirrer_neighbors[0]
    
    # Return first heater/stirrer found
    elif heater_neighbors:
        stirrer = heater_neighbors[0]
    
    return stirrer

def get_reagent_vessel(graph: MultiDiGraph, reagent: str) -> Optional[str]:
    """Get vessel containing given reagent.

    Args:
        reagent (str): Name of reagent to find vessel for.

    Returns:
        str: ID of vessel containing given reagent.
    """

    for node, data in graph.nodes(data=True):
        if data['class'] == CHEMPUTER_FLASK:
            if data['chemical'] == reagent:
                return node
    return None

def get_backbone(graph, ordered=False):
    """Get list of all valves that have a pump attached.

    Args:
        graph (MultiDiGraph): Graph to check
        ordered (bool): Order the backbone or not

    Raises:
        XDLError: No backbone found

    Returns:
        List[str]: List of all backbone valves
    """
    
    backbone = []
    
    # Iterate through all valves
    for valve in graph_valves(graph):
        has_pump = False
        for _, neighbor_data in undirected_neighbors(
                graph, valve, data=True):
            if neighbor_data['class'] == "ChemputerTricontC3000":
                has_pump = True
                break
        if has_pump:
            backbone.append(valve)

    # Order not important just return
    if not ordered:
        return backbone

    # Order from start to finish
    else:
        backbone_end_valves = get_backbone_end_valves(graph, backbone)
        if len(backbone_end_valves) == 2:
            start = backbone_end_valves[0]
            end = backbone_end_valves[1]
            if graph.nodes[start]['x'] > graph.nodes[end]['x']:
                start = backbone_end_valves[1]
                end = backbone_end_valves[0]
            ordered_backbone = [start]
            node = start
            while node != end:
                for neighbor in undirected_neighbors(graph, node):
                    if (neighbor in backbone
                            and neighbor not in ordered_backbone):
                        node = neighbor
                        ordered_backbone.append(node)
                        break
            return ordered_backbone

        elif len(backbone_end_valves) == 1:
            return backbone_end_valves

        else:
            raise XDLError(
                f'No backbone found.\n\
Backbone end valves: {backbone_end_valves}\n\
Backbone valves: {backbone}.'
            )

def get_backbone_end_valves(graph, backbone):
    """Get two valves at each end of backbone.

    Args:
        graph (MultiDiGraph): Graph to search
        backbone (List[str]): List of backbone valves

    Returns:
        List[str]: Valves at each end of the backbone
    """

    backbone_end_valves = []
    for valve in backbone:
        valve_neighbors = 0
        for neighbor, _ in undirected_neighbors(
                graph, valve, data=True):
            if neighbor in backbone:
                valve_neighbors += 1
        if valve_neighbors == 1:
            backbone_end_valves.append(valve)
    return backbone_end_valves

def get_waste_vessel(graph, vessel):
    """Get nearest waste vessel to node.

    Args:
        graph (MultiDiGraph): Graph to check
        vessel (str): Vessel to check

    Returns:
        str: Waste vessel
    """

    waste = get_waste_on_valve(graph, vessel)
    if not waste:
        waste = get_nearest_node(graph, vessel, CHEMPUTER_WASTE)
    return waste

def get_waste_on_valve(graph, vessel):
    """Get waste vessel connected to backbone valve connected to node. If
    node given is a backbone valve just use that.

    Args:
        graph (MultiDiGraph): Graph to check
        vessel (str): Vessel to check

    Returns:
        Optional[str]: Waste vessel if found, else None
    """

    # Vessel is valve
    if graph.nodes[vessel]['class'] == "ChemputerTricontC3000":
        return _waste_on_valve(graph, vessel)

    # vessel is not valve, find connected valve then find waste.
    else:
        for node, data in undirected_neighbors(graph, vessel, data=True):
            if data['class'] == "ChemputerTricontC3000":
                waste = _waste_on_valve(graph, node)
                if waste:
                    return waste
    return None

def _waste_on_valve(graph, valve):
    """Used by get_waste_on_valve to get waste connected to given valve.

    Args:
        graph (MultiDiGraph): Graph to search
        valve (str): Valve to check

    Returns:
        Optional[str]: Waste vessel if found else None
    """

    has_pump = False
    waste = None

    # Iterate through all neighbors of the valve
    for valve_neighbor, valve_neighbor_data in undirected_neighbors(
        graph, valve, data=True
    ):
        # Found a waste vessel
        if valve_neighbor_data['class'] == CHEMPUTER_WASTE:
            waste = valve_neighbor
        elif valve_neighbor_data['class'] == "ChemputerTricontC3000":
            has_pump = True
        if has_pump and waste:
            return waste
    return None

def get_flush_tube_vessel(graph, vessel) -> Optional[str]:
    """Look for gas vessel to flush tube with after Add steps. Vessel must be on
    the backbone.

    Args:
        graph (MultiDiGraph): Graph to check
        vessel (str): Vessel to check

    Returns:
        str: Flask to use for flushing tube.
            Preference is nitrogen > air > None.
    """
    inert_gas_flasks = []
    air_flasks = []
    for valve in get_backbone(graph):
        for neighbor, data in undirected_neighbors(graph, valve, data=True):
            if data['class'] == CHEMPUTER_FLASK:
                for element in data['chemical'].lower().split():
                    if element in INERT_GAS_SYNONYMS:
                        inert_gas_flasks.append(neighbor)

                    elif element == AIR:
                        air_flasks.append(neighbor)

    if inert_gas_flasks:
        if len(inert_gas_flasks) == 1:
            return inert_gas_flasks[0]
        else:
            path_lengths = {}
            for inert_gas_flask in inert_gas_flasks:
                path_lengths[inert_gas_flask] = shortest_path_length(
                    graph, inert_gas_flask, vessel)
            
            sorted_dict = dict(sorted(path_lengths.items(), key=lambda item: item[1]))
            return list(sorted_dict)[0]

    elif air_flasks:
        if len(air_flasks) == 1:
            return air_flasks[0]
        else:
            path_lengths = []
            for air_flask in air_flasks:
                path_lengths.append(
                    air_flask,
                    shortest_path_length(
                        graph, air_flask, vessel
                    )
                )
            return sorted(air_flasks, key=lambda x: x[1])[0][0]

    return None

def get_chempiler(graph: MultiDiGraph, device_modules: List = []) -> Chempiler:
    """Creates a Chempiler object

    Args:
        graph (MultiDiGraph): Chempiler graph
        device_modules (List, optional): Device module to load into
                                        the chempiler. Defaults to [].

    Returns:
        Chempiler: Chempiler object
    """

    return Chempiler(
        experiment_code="null",
        output_dir='',
        simulation=True,
        device_modules=[ChemputerAPI, commanduinolabware] + device_modules,
        graph_file=graph
    )

def get_vessel_type(graph: MultiDiGraph, vessel: str) -> Optional[str]:
    """Gets the type of vessel from the graph

    Args:
        graph (MultiDiGraph): Graph to check
        vessel (str): Name of the vessel

    Returns:
        Optional[str]: Vessel type, None if not found
    """

    # Get the vessel type
    vessel_class = graph.nodes[vessel]['class']
    if vessel_class in FILTER_CLASSES:
        return 'filter'
    elif vessel_class in REACTOR_CLASSES:
        return 'reactor'
    elif vessel_class in SEPARATOR_CLASSES:
        return 'separator'
    elif vessel_class in FLASK_CLASSES:
        return 'flask'
    return None

def get_syringe(graph, src, dest):
    """Determines if a node has a syringe attatched to it

    Args:
        graph (MultiDiGraph): Graph to check
        vessel (str): Node to check for

    Returns:
        neighbor: pump attatched
    """

    # Try and find all shortest paths from one node to another
    try:
        paths = [p for p in nx.all_simple_paths(graph, src, dest)]
    except NetworkXNoPath:
        raise NetworkXNoPath
    
    for path in paths.copy():
        if path[0] == src and path[-1] == dest:
            for node in path[1:-1]:
                if graph.nodes[node]['class'] == 'ChemputerTricontC3000':
                    pass
                else:
                    paths.remove(path)
                    break

    shortest_path = min(paths, key=lambda x: len(x))
    last_syringe = shortest_path[-2]
    
    return last_syringe


def node_in_graph(graph: MultiDiGraph, node: str) -> bool:
    """Determines if a node is present within the graph

    Args:
        graph (MultiDiGraph): Graph to check
        node (str): Node to check for

    Returns:
        bool: Node is present in the graph
    """

    return node in graph.nodes()

def graph_flasks(graph, data=False) -> str:
    """Generator to iterate through all ChemputerFlasks in graph.

    Args:
        graph (MultiDiGraph): Graph
        data (bool): Give node data in (node, data) tuple. Defaults to False.

    Yields:
        str: Flask from the graph
    """

    for item in graph_iter_class(graph, CHEMPUTER_FLASK, data=data):
        yield item

def graph_valves(graph: MultiDiGraph, data: bool = False) -> str:
    """Generator to iterate through all ChemputerValves in graph.

    Args:
        graph (MultiDiGraph): Graph
        data (bool): Give node data in (node, data) tuple. Defaults to False.
    """
    for item in graph_iter_class(graph, "ChemputerTricontC3000", data=data):
        yield item

def graph_iter_class(
    graph: MultiDiGraph, target_class: Union[List, str], data: bool = False
) -> Tuple[str, Dict[str, str]]:
    """Iterates through all classes in the graph

    Args:
        graph (MultiDiGraph): Graph to check
        target_class (Union[List,str]): Class to check for. Can be single class
            or list of classes.
        data (bool, optional): Use graph data or not. Defaults to False.

    Yields:
        Tuple[str, Dict[str, str]]: Node and data, or just Node
    """
    # If single target class given convert to list for uniform behaviour.
    if type(target_class) is str:
        target_class = [target_class]

    # Iterate through nodes looking for nodes with target class.
    for node, node_data in graph.nodes(data=True):
        if node_data['class'] in target_class:
            if data:
                yield node, node_data
            else:
                yield node

def graph_wastes(graph: Dict, data: bool = False) -> str:
    """Generator to iterate through all ChemputerWastes in graph.

    Args:
        graph (MultiDiGraph): Graph
        data (bool): Give node data in (node, data) tuple. Defaults to False.

    Yields:
        str: Valve from the graph
    """

    for item in graph_iter_class(graph, CHEMPUTER_WASTE, data=data):
        yield item

#####################
#   Reactionware    #
#####################

def get_reactionware_path(graph: MultiDiGraph, src: str, dest:str = None): 
    """
    Get the path to follow to transfer liquids within the monolitic reactionware
    
    Args:
        src: (str) module source
        dest: (str) destination module. Defaults collector cartridge, which should be the last cartrdige
    
    Returns:
        path, ports: (list)
    """
    # Initialize ports
    ports = []
    # Get last reactionware module from src if dest not defined
    if not dest:
        dest = get_last_reactionware(graph,src)
    # If src is already a collector
    if src == dest:
        _, port = get_pneumatic_controller(graph,src)
        ports.append(port)
        return src, ports
    try:
        # Get all paths from src to dest
        paths = [p for p in nx.all_simple_paths(graph, src, dest)] 
        # Get short path
        path = paths[0]
        for item in path:
            # Get ports to the manifold
            _, port = get_pneumatic_controller(graph,item)
            ports.append(port)
        return path, ports 
    except NetworkXNoPath: 
        raise NetworkXNoPath

def get_reactionware_tree(graph: MultiDiGraph, vessel: str): 
    """
    Gets all the reactionware monoliths prior to the src
        
    Returns:
        path: (list)
    """
    # Keep orignal vessel name. Vessel will be renamed 
    # during predecssor search
    original_vessel = vessel

    # Set flag for breaking loop
    done_p = False 
    # Past modules of vessel. Vessel can't be connected to it
    prior_modules = []
    prior_ports = []
    # This is when multiple cartridges are connected to one module
    foward_modules = []
    ports_foward = []
    # Iterate through predecessors nodes
    while True: 
        if not done_p: 
            length = len(prior_modules) 
            # Get all predecessors from vessel
            predecessor_list = [n for n in graph.predecessors(vessel)]
            for node in predecessor_list:
                # Add reactionware modules to prior modules
                if graph.nodes[node]['class'] == "Reactionware":
                    # Add prior modules and ports
                    prior_modules.append(node)
                    # Any successors of those previous modules
                    branch_list = [n for n in graph.successors(node)]
                    # If reactionware is branched, add to prior modules all the different branches
                    for branch in branch_list:
                        if branch != original_vessel and graph.nodes[branch]['class'] == "Reactionware":
                            if branch not in branch_list:
                                # Add prior modules and ports
                                prior_modules.append(branch)
                    # Go to the next module
                    vessel = node 
            # Stop if there is no prior modules, or if count did not increase
            if len(prior_modules) == length or len(prior_modules) == 0: 
                done_p = True 
                break 
        else: 
            break 
    
    # Add ports to modules
    for module in prior_modules:
        _, port = get_pneumatic_controller(graph,module)
        prior_ports.append(port)

    # Foward modules

    # Get the last module, based on the original vessel
    last_reactionware = get_last_reactionware(graph, original_vessel)
    # Get path (inlcuding ports) to the last module
    foward_modules, ports_foward = get_reactionware_path(graph,original_vessel,last_reactionware)
    
    return prior_modules, prior_ports, foward_modules, ports_foward

def get_trap_waste(graph):
    """Get vacuum trap vessel connected to backbone valve connected to node. 
    """
    for node in graph.nodes:
        if graph.nodes[node]['name'] == "Trap":
            trap = node
        if graph.nodes[node]['name'] == 'collector':
            collector = node
    
    return trap, collector

def get_last_reactionware(graph: MultiDiGraph, vessel: str):
    """Return last reactionware in the monolith 
    Args:
        vessel (str): Vessel to find the last reactionware connected to
        graph (MultiDiGraph): Graph containing reactionware monolith
    Returns:
        vessel
    """
    while True:
        neighbor_list = [n for n in graph.successors(vessel)]
        if len(neighbor_list) > 0:
            neighbor = neighbor_list[0]
            if graph.nodes[vessel]['class'] == "Reactionware" and \
                graph.nodes[neighbor]['class'] == "Reactionware":
                vessel = neighbor
            else:
                break
        else:
            break
    return vessel    

def get_sensors_ports(graph: MultiDiGraph):
    """Return last reactionware in the monolith 
    Args:
        vessel (str): Vessel to find the last reactionware connected to
        graph (MultiDiGraph): Graph containing reactionware monolith
    Returns:
        vessel
    """
    sensors = []
    for _, node in graph.nodes(data=True):
        if "sensor" in node:
            _, port = get_pneumatic_controller(graph,node['name'])
            sensors.append(port)
    return sensors


#####################
#      SPPS         #
#####################

def clean_sequence(sequence: Dict[str,dict]) -> Dict[str, dict]:
    """Cleans the parameters needed for SPPS synthesis 
    Args:
        sequence (Dict): pepide sequence to be used
    """
    
    # Remove peptide bound to resin
    sequence.popitem()
    
    # fill out conditions
    for amino_acid, params in sequence.items():
        if not 'temp' in params.keys():
            params['temp'] = PEPTIDE_DEFAULT_TEMP
        if not 'time' in params.keys():
            params['time'] = PEPTIDE_DEFAULT_TIME
        if not 'couplings' in params.keys():
            params['couplings'] = PEPTIDE_DEFAULT_TIME

    return sequence

#####################
#      OSPS         #
#####################

def get_nucleobases_pumps(graph: MultiDiGraph, vessel: str) -> Dict:
    """Gets all the syringes where the nucleobases will be added, 
    to use them as mixing vessels before addition 
    Args:
        graph (MultiDiGraph): graph containing location info
    Returns:
        syringes (Dict): List of syringes attached to pump
    """
    syringes = {}

    for node in graph.nodes(data=False):
        if node in NUCLEOBASES:
            syringes[node] = get_syringe(graph,node,vessel) 
    
    return syringes