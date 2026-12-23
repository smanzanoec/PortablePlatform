"""Fixtures for XDL XML blueprints tests in test_blueprint_xdl_xml.py (i.e.
blueprints that can be declared directly in XDL XML files)
"""
from typing import List, Tuple, Dict, Any
from xdl.xdl import XDL, Context

def check_props(xdl_object: XDL, prop_list: List[Tuple[str, Dict[str, Any]]]):
    """ Given a xdl objects, iterates through steps and asserts that the step
    props match those in the equivalent step in the prop_list.

    Args:
        xdl_object (XDL): XDL object that has been prepared for execution.
        prop_list (List[Tuple[str, Dict[str, Any]]]): list of step name
            tuples and their associated props and values. Should be spawned from
            the same xdl file as the xdl_object.
    """
    for i, (step_name, props) in enumerate(prop_list):
        step = xdl_object.steps[i]
        assert step.name == step_name
        assert type(step.context) == Context

        for prop, prop_value in props.items():
            step_value = getattr(step, prop)
            if type(step_value) == float:
                step_value = round(step_value, 4)
            assert step_value == prop_value

def parameter_resolution_props() -> List[Tuple[str, Dict[str, Any]]]:
    """List of final steps that will be spawned from 'parameter_resolution.xdl'
    and their final props.

    Returns:
        List[Tuple[str, Dict[str, Any]]]: list of step name tuples and their
            associated props and values.
    """
    return [
        # BLUEPRINT USE 1
        (
            'Add',
            {
                'reagent': 'Z-Hyp-OH',
                'vessel': 'reactor',
                'amount': '1 eq',
                'mass': 0.9284,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'PPh3',
                'vessel': 'reactor',
                'amount': '1.197 eq',
                'mass': 1.0989,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'THF',
                'volume': 5,
                'time': 10 * 60,
                'blueprint_spawned': True
            }
        ),
        (
            'HeatChill',
            {
                'vessel': 'reactor',
                'temp': 25,
                'time': 8 * 60 * 60,
                'stir': True,
                'blueprint_spawned': True
            }
        ),
        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'diethyl ether',
                'volume': 10,
                'time': 300,
                'blueprint_spawned': True
            }
        ),

        # BLUEPRINT USE 2 (double amount and volumes)
        (
            'Add',
            {
                'reagent': 'Z-Hyp-OH',
                'vessel': 'reactor',
                'amount': '1 eq',
                'mass': 1.8568,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'PPh3',
                'vessel': 'reactor',
                'amount': '1.197 eq',
                'mass': 2.1977,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'THF',
                'volume': 10,
                'time': 10 * 60,
                'blueprint_spawned': True
            }
        ),
        (
            'HeatChill',
            {
                'vessel': 'reactor',
                'temp': 25,
                'time': 16 * 60 * 60,
                'stir': True,
                'blueprint_spawned': True
            }
        ),
        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'diethyl ether',
                'volume': 13,
                'time': 300,
                'blueprint_spawned': True
            }
        ),
        (
            'Wait',
            {
                'time': 3 * 60,
                'blueprint_spawned': False
            }
        )
    ]

def mitsunobu_props() -> List[Tuple[str, Dict[str, Any]]]:
    """List of final steps that will be spawned from 'Mitsunobu_blueprint.xdl'
    and their final props.

    Returns:
        List[Tuple[str, Dict[str, Any]]]: list of step name tuples and their
            associated props and values.
    """
    return [
        (
            'Add',
            {
                'reagent': 'Z-Hyp-OH',
                'vessel': 'reactor',
                'amount': '1 eq',
                'mass': 0.9284,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'PPh3',
                'vessel': 'reactor',
                'amount': '1.197 eq',
                'mass': 1.0989,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'THF',
                'volume': 16.2,
                'time': 60,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'DIAD_vial',
                'solvent': 'THF',
                'volume': 2,
                'time': 60,
                'blueprint_spawned': True
            }
        ),

        (
            'HeatChillToTemp',
            {
                'vessel': 'reactor',
                'temp': 0,
                'stir': True,
                'blueprint_spawned': True
            }
        ),

        (
            'Transfer',
            {
                'from_vessel': 'DIAD_vial',
                'to_vessel': 'reactor',
                'volume': 100,
                'time': 600,
                'rinsing_volume': 1,
                'rinsing_repeats': 3,
                'rinse_withdrawal_excess': 0,
                'blueprint_spawned': True
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'THF',
                'blueprint_spawned': True
            }
        ),
        (
            'ResetHandling',
            {
                'solvent': 'diethyl ether',
                'blueprint_spawned': True
            }
        ),
        (
            'HeatChill',
            {
                'vessel': 'reactor',
                'temp': 25,
                'time': 8 * 60 * 60,
                'stir': True,
                'blueprint_spawned': True
            }
        ),

        (
            'Evaporate',
            {
                'vessel': 'reactor',
                'temp': 45,
                'time': 60 * 60,
                'pressure': 50,
                'mode': 'auto',
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'diethyl ether',
                'volume': 20,
                'time': 300,
                'blueprint_spawned': True
            }
        ),

        (
            'Transfer',
            {
                'from_vessel': 'reactor',
                'to_vessel': 'rotavap',
                'rinsing_volume': 20,
                'rinsing_repeats': 3,
                'rinse_withdrawal_excess': 0,
                'volume': 100,
                'blueprint_spawned': False
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'diethyl ether',
                'blueprint_spawned': False
            }
        ),

        (
            'Evaporate',
            {
                'vessel': 'rotavap',
                'time': 30 * 60,
                'blueprint_spawned': False
            }
        ),

        (
            'Dry',
            {
                'vessel': 'rotavap',
                'time': 30 * 60,
                'blueprint_spawned': False
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'methanol',
                'blueprint_spawned': False
            }
        ),

        (
            'Repeat',
            {
                'repeats': 2
            }
        )
    ]

def mitsunobu_equivalence_props() -> List[Tuple[str, Dict[str, Any]]]:
    """List of final steps that will be spawned from
    'Mitsunobu_blueprint_equiv_references.xdl' and their final props.

    Returns:
        List[Tuple[str, Dict[str, Any]]]: list of step name tuples and their
            associated props and values.
    """
    return [
        (
            'Add',
            {
                'reagent': 'Z-Hyp-OH',
                'vessel': 'reactor',
                'amount': '1 eq',
                'mass': 0.9284,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'PPh3',
                'vessel': 'reactor',
                'amount': '1.197 eq',
                'mass': 1.0989,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'THF',
                'volume': 16.2,
                'time': 60,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'DIAD_vial',
                'solvent': 'THF',
                'volume': 2,
                'time': 60,
                'blueprint_spawned': True
            }
        ),

        (
            'HeatChillToTemp',
            {
                'vessel': 'reactor',
                'temp': 0,
                'stir': True,
                'blueprint_spawned': True
            }
        ),

        (
            'Transfer',
            {
                'from_vessel': 'DIAD_vial',
                'to_vessel': 'reactor',
                'volume': 100,
                'time': 600,
                'rinsing_volume': 1,
                'rinsing_repeats': 3,
                'rinse_withdrawal_excess': 0,
                'blueprint_spawned': True
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'THF',
                'blueprint_spawned': True
            }
        ),
        (
            'ResetHandling',
            {
                'solvent': 'diethyl ether',
                'blueprint_spawned': True
            }
        ),
        (
            'HeatChill',
            {
                'vessel': 'reactor',
                'temp': 25,
                'time': 8 * 60 * 60,
                'stir': True,
                'blueprint_spawned': True
            }
        ),

        (
            'Evaporate',
            {
                'vessel': 'reactor',
                'temp': 45,
                'time': 60 * 60,
                'pressure': 50,
                'mode': 'auto',
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'diethyl ether',
                'volume': 20,
                'time': 300,
                'blueprint_spawned': True
            }
        ),
        # MITSUNOBU 2
        (
            'Add',
            {
                'reagent': 'Z-Hyp-OH',
                'vessel': 'reactor',
                'amount': '1 eq',
                'mass': 1.0113,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'PPh3',
                'vessel': 'reactor',
                'amount': '1.197 eq',
                'mass': 1.197,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'THF',
                'volume': 16.2,
                'time': 60,
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'DIAD_vial',
                'solvent': 'THF',
                'volume': 2,
                'time': 60,
                'blueprint_spawned': True
            }
        ),

        (
            'HeatChillToTemp',
            {
                'vessel': 'reactor',
                'temp': 0,
                'stir': True,
                'blueprint_spawned': True
            }
        ),

        (
            'Transfer',
            {
                'from_vessel': 'DIAD_vial',
                'to_vessel': 'reactor',
                'volume': 100,
                'time': 600,
                'rinsing_volume': 1,
                'rinsing_repeats': 3,
                'rinse_withdrawal_excess': 0,
                'blueprint_spawned': True
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'THF',
                'blueprint_spawned': True
            }
        ),
        (
            'ResetHandling',
            {
                'solvent': 'diethyl ether',
                'blueprint_spawned': True
            }
        ),
        (
            'HeatChill',
            {
                'vessel': 'reactor',
                'temp': 25,
                'time': 8 * 60 * 60,
                'stir': True,
                'blueprint_spawned': True
            }
        ),

        (
            'Evaporate',
            {
                'vessel': 'reactor',
                'temp': 45,
                'time': 60 * 60,
                'pressure': 50,
                'mode': 'auto',
                'blueprint_spawned': True
            }
        ),

        (
            'Dissolve',
            {
                'vessel': 'reactor',
                'solvent': 'diethyl ether',
                'volume': 20,
                'time': 300,
                'blueprint_spawned': True
            }
        ),
        # standard steps
        (
            'Transfer',
            {
                'from_vessel': 'reactor',
                'to_vessel': 'rotavap',
                'rinsing_volume': 20,
                'rinsing_repeats': 3,
                'rinse_withdrawal_excess': 0,
                'volume': 100,
                'blueprint_spawned': False
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'diethyl ether',
                'blueprint_spawned': False
            }
        ),

        (
            'Evaporate',
            {
                'vessel': 'rotavap',
                'time': 30 * 60,
                'blueprint_spawned': False
            }
        ),

        (
            'Dry',
            {
                'vessel': 'rotavap',
                'time': 30 * 60,
                'blueprint_spawned': False
            }
        ),

        (
            'ResetHandling',
            {
                'solvent': 'methanol',
                'blueprint_spawned': False
            }
        ),

        (
            'Add',
            {
                'reagent': 'PPh3',
                'vessel': 'reactor',
                'amount': '1 eq',
                'mass': 1,
                'volume': None,
                'blueprint_spawned': False
            }
        )
    ]

def simple_blueprint_props() -> List[Tuple[str, Dict[str, Any]]]:
    """List of final steps that will be spawned from
    'simple_blueprint_no_equivs.xdl' and their final props.

    Returns:
        List[Tuple[str, Dict[str, Any]]]: list of step name tuples and their
            associated props and values.
    """
    return [
        (
            'Add',
            {
                'reagent': 'histidine',
                'vessel': 'reactor_01',
                'amount': "1 g",
                'mass': 1,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'histidine',
                'vessel': 'reactor_02',
                'amount': "0.25 g",
                'mass': 0.25,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'histidine',
                'vessel': 'reactor_03',
                'amount': "0.75 g",
                'mass': 0.75,
                'volume': None,
                'blueprint_spawned': True
            }
        ),

        (
            'Wait',
            {
                'time': 30,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'water',
                'vessel': 'reactor_01',
                'amount': None,
                'mass': None,
                'volume': 2,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'acetonitrile_water',
                'vessel': 'reactor_02',
                'amount': "2.6 mL",
                'mass': None,
                'volume': 2.6,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'water',
                'vessel': 'reactor_01',
                'amount': None,
                'mass': None,
                'volume': 1,
                'blueprint_spawned': True
            }
        ),

        (
            'Wait',
            {
                'time': 30,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'water',
                'vessel': 'reactor_01',
                'amount': None,
                'mass': None,
                'volume': 2,
                'blueprint_spawned': False
            }
        ),
    ]

def transfer_liquids_props() -> List[Tuple[str, Dict[str, Any]]]:
    """List of final steps and corresponding props that will be spawned from
    'simple_blueprint_ALC3_with_params.xdl'transfer liquid blueprint only.

    Returns:
        List[Tuple[str, Dict[str, Any]]]: list of step name tuples and their
            associated props and values.
    """
    return [
        (
            'CMove',
            {
                'from_vessel': 'reactor_01',
                'to_vessel': 'reactor_03',
                'volume': 1,
                'blueprint_spawned': True
            }
        ),

        (
            'CMove',
            {
                'from_vessel': 'reactor_02',
                'to_vessel': 'reactor_03',
                'volume': 1,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'water',
                'vessel': 'reactor_01',
                'amount': None,
                'mass': None,
                'volume': 1,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'water',
                'vessel': 'reactor_02',
                'amount': None,
                'mass': None,
                'volume': 1,
                'blueprint_spawned': True
            }
        ),

        (
            'Add',
            {
                'reagent': 'water',
                'vessel': 'reactor_03',
                'amount': None,
                'mass': None,
                'volume': 1,
                'blueprint_spawned': True
            }
        ),

        (
            'CMove',
            {
                'from_vessel': 'reactor_03',
                'to_vessel': 'reactor_01',
                'volume': 1,
                'blueprint_spawned': True
            }
        ),
    ]
