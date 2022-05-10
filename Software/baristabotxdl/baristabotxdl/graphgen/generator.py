"""
.. module:: graphgen.generator
    :platforms: Unix, Windows
    :synopsis: Generates a graph object from a graph file
                It also includes reactionware prototypes

"""
# Std
from typing import Dict, List
import json
import os

# Other
from networkx.readwrite import node_link_data
from ..cartgen import CartridgeGenerator

# XDL
from xdl.errors import XDLError
from xdl.utils.logging import get_logger
from xdl.utils.graph import get_graph

from .get_graph_spec import get_graph_spec
from .apply_graph_spec import apply_spec_to_template

from xdl.errors import XDLError
from networkx.readwrite import node_link_data

HERE = os.path.abspath(os.path.dirname(__file__))
DEFAULT_TEMPLATE = os.path.join(HERE, 'baristabot-template.json')

def graph_from_template(
    xdl_obj,
    template: str = None,
    save: str = None,
    auto_fix_issues: bool = False,
    ignore_errors: List = []
) -> Dict:
    """Generates a NetworkX graph  object from the template file 
        along with a reactionware prototype

    Args:
        xdl_obj (XDL): [description]
        template (str, optional): Path to template file. Defaults to None.
        save (str, optional): Where to save the new template. Defaults to None.
        auto_fix_issues (bool, optional): Fix issues automatically.
                                            Defaults to False.
        ignore_errors (List, optional): List of errors to ignore.
                                        Defaults to [].

    Raises:
        XDLError: Errors raised in graph creation/generation

    Returns:
        Dict: Newly created graph
        stl: STL file of prototype
        ccad: ccad file of prototype
    """
    # Create a graph object from given template
    template = DEFAULT_TEMPLATE
    graph = get_graph(template)
    
    # Get the specification of the graph
    graph_spec = get_graph_spec(xdl_obj, graph)

    # Apply the new graph spec to the template
    apply_spec_to_template(xdl_obj, graph_spec, graph)

    # Design modules based on the xdl_obj
    cartgen = CartridgeGenerator(xdl_obj)

    # Generate templates
    cartgen._generate_templates()
    
    # Convert templates into assembly
    cartgen._build(xdl_obj)

    # Print modules properties
    print('\nCartridge Setup\n---------------\n')
    cartgen.print_templates()

    if save:
        # Convert ports to strings
        for _, _, data in graph.edges(data=True):
            if type(data['port']) == list:
                src_port = data['port'][0]
                dest_port = data['port'][1]
                data['port'] = f'({src_port},{dest_port})'
        data = node_link_data(graph)
        with open(f'{save}.json', 'w') as fd:
            json.dump(data, fd, indent=2)
        
        # Save ccad files for Chemscad
        cartgen.save_ccad(save)
        
        # Get an appropiate answer
        answer = None
        while answer not in ['','y','n','yes','no']:
            answer = input("Would you like to save the respective STL files?  ")
        # if yes, save stl
        if answer.lower() == "yes" or answer.lower() == 'y':
            cartgen.save_stl(save, hd=False)
        else:
            pass

    return graph
