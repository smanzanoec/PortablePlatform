"""Tests for XDL XML blueprints (i.e. blueprints that can be declared
directly in XDL XML files)
"""
from .blueprint_fixtures import (
    check_props,
    mitsunobu_props,
    mitsunobu_equivalence_props,
    simple_blueprint_props,
    transfer_liquids_props
)

#  std
import os
import pytest

#  relative
from xdl import XDL
from xdl.context import Context
from xdl.errors import (
    BPReagentNotMappedError, BPVesselNotMappedError, XDLError
)
from tests.utils import generic_chempiler_test

try:
    from chemputerxdl import ChemputerPlatform
except ModuleNotFoundError:
    pass

HERE = os.path.dirname(__file__)
FILES = os.path.join(HERE, '..', '..', 'files')

@pytest.fixture
def mitsunobu_fixture():
    return mitsunobu_props()

@pytest.fixture
def mitsunobu_equivs_fixture():
    return mitsunobu_equivalence_props()

@pytest.fixture
def simple_blueprint_fixture():
    return simple_blueprint_props()

@pytest.fixture
def transfer_liquids_fixture():
    return transfer_liquids_props()

@pytest.mark.chemputer
def test_equivalence_references_prepare_for_execution(mitsunobu_equivs_fixture):
    """
    Checks final amounts are correct for blueprint-specific
    equivalence references and blueprints / steps whos equivalence
    reference is provided upon prepare for execution.

    Args:
        ugi_heck_fixture (List[Tuple[str, Dict[str, Any]]]): list of step name
            tuples and their associated props and values. Spawned from
            'Mitsunobu_blueprint_equiv_references.xdl'
    """
    xdl_file = os.path.join(
        FILES, 'Mitsunobu_blueprint_equiv_references.xdl'
    )
    graph_file = os.path.join(
        FILES, 'Chemify149_Mitsunobu.json'
    )

    x = XDL(xdl_file, platform=ChemputerPlatform)

    x.prepare_for_execution(
        graph_file=graph_file,
        interactive=False,
        equiv_reference="PPh3",
        equiv_amount="1 g"
    )

    for i, (step_name, props) in enumerate(mitsunobu_equivs_fixture):
        step = x.steps[i]
        assert step.name == step_name

    check_props(xdl_object=x, prop_list=mitsunobu_equivs_fixture)

@pytest.mark.chemputer
def test_mitsunobu_blueprint(mitsunobu_fixture):
    """Validate Mitsunobu blueprint, which contains blueprint-specific
    equivalence reference.

    Args:
        mitsunobu_fixture (List[Tuple[str, Dict[str, Any]]]): list of step name
            tuples and their associated props and values. Spawned from
            'Mitsunobu_blueprint.xdl'
    """
    xdl_file = os.path.join(
        FILES, 'Mitsunobu_blueprint.xdl'
    )
    graph_file = os.path.join(
        FILES, 'Chemify149_Mitsunobu.json'
    )

    x = XDL(xdl_file, platform=ChemputerPlatform)

    x.prepare_for_execution(
        graph_file=graph_file,
        interactive=False,
        equiv_reference="PPh3",
        equiv_amount="2 mol"
    )

    for i, (step_name, props) in enumerate(mitsunobu_fixture):
        step = x.steps[i]
        assert step.name == step_name
        assert type(step.context) == Context

        ref_reagent = step.context._reference_reagent.name

        if props.get('blueprint_spawned'):
            assert ref_reagent == 'Z-Hyp-OH'
        else:
            assert ref_reagent == 'PPh3'

    check_props(xdl_object=x, prop_list=mitsunobu_fixture)

@pytest.mark.chemputer
def test_non_blueprint_xml_invalid_step_prop():
    """Tests non-blueprint step prop validation in a blueprint-containing XDL.
    """
    xdl_file = os.path.join(
        FILES, 'Mitsunobu_blueprint_invalid_step_props.xdl'
    )

    with pytest.raises(
        XDLError,
        match='flibits is not a valid attribute for ResetHandling'
    ):
        XDL(xdl_file, platform=ChemputerPlatform)

@pytest.mark.chemputer
def test_blueprint_xml_invalid_step_prop():
    """Tests blueprint step prop validation in a blueprint-containing XDL.
    """
    xdl_file = os.path.join(
        FILES, 'Mitsunobu_blueprint_invalid_bp_step_props.xdl'
    )

    with pytest.raises(
        XDLError,
        match='flibits is not a valid attribute for ResetHandling'
    ):
        XDL(xdl_file, platform=ChemputerPlatform)

@pytest.mark.chemputer
def test_blueprint_no_equivs(simple_blueprint_fixture):
    """Validate Mitsunobu blueprint, which contains blueprint-specific
    equivalence reference.

    Args:
        mitsunobu_fixture (List[Tuple[str, Dict[str, Any]]]): list of step name
            tuples and their associated props and values. Spawned from
            'Mitsunobu_blueprint.xdl'
    """
    xdl_file = os.path.join(
        FILES, 'simple_blueprint_ALC3_no_equivs.xdl'
    )
    graph_file = os.path.join(
        FILES, 'ALC3_testing_graph_no_DF.json'
    )

    x = XDL(xdl_file, platform=ChemputerPlatform)
    x.prepare_for_execution(
        graph_file=graph_file,
        interactive=False
    )

    for i, (step_name, props) in enumerate(simple_blueprint_fixture):
        step = x.steps[i]
        assert step.name == step_name

        ref_reagent = step.context._reference_reagent

        if step.blueprint_spawned:
            assert ref_reagent is None
        else:
            assert ref_reagent is None

        # check nothing funky is happening with context eq calculations
        assert step.context._equiv_moles is None
        assert step.context.equivalents_to_mass() is None
        assert step.context.amount_to_mass() is None
        assert step.context.moles_to_mass() is None
        assert step.context.moles_to_volume() is None
        assert step.context.equivalents_to_volume() is None

    check_props(xdl_object=x, prop_list=simple_blueprint_fixture)

@pytest.mark.chemputer
def test_blueprint_mapping_from_synthesis_error(transfer_liquids_fixture):
    """
    Test error is raised when hardware and reagents are not explicitly mapped
    / mapping of objects from main synthesis is not possible.
    """

    xdl_file = os.path.join(
        FILES, 'simple_blueprint_ALC3_two_blueprint_refs_unmapped_params.xdl'
    )
    graph_file = os.path.join(
        FILES, 'ALC3_testing_graph_no_DF.json'
    )

    x = XDL(xdl_file, platform=ChemputerPlatform)

    # make sure no random values are assigned when parameters are used but
    # not defined
    with pytest.raises(KeyError):
        x.prepare_for_execution(
            graph_file=graph_file,
            interactive=False,
            equiv_reference="histidine",
            equiv_amount="5 g"
        )

    # check error is raised when reagent is used in BP but not explicitly
    # mapped
    xdl_file_2 = os.path.join(
        FILES, 'simple_blueprint_ALC3_with_params.xdl'
    )
    graph_file_2 = os.path.join(
        FILES, 'ALC3_testing_graph_no_DF.json'
    )

    x2 = XDL(xdl_file_2, platform=ChemputerPlatform)

    with pytest.raises(BPReagentNotMappedError):
        x2.prepare_for_execution(
            graph_file=graph_file_2,
            interactive=False,
            equiv_reference="water",
            equiv_amount="2 mL"
        )

@pytest.mark.chemputer
def test_recursive_blueprint(mitsunobu_fixture):
    """Validate Mitsunobu_recursive_blueprint, which contains blueprint-specific
    equivalence reference, recursive_blueprint,
    unique recursive blueprint equiv reference,
    use of equivalents and parameters resolution in all levels of blueprints.

    Args:
        mitsunobu_fixture (List[Tuple[str, Dict[str, Any]]]): list of step name
            tuples and their associated props and values. Spawned from
            'Mitsunobu_blueprint.xdl'
    """
    xdl_file = os.path.join(
        FILES, 'Mitsunobu_recursive_blueprint.xdl'
    )
    graph_file = os.path.join(
        FILES, 'Chemify149_Mitsunobu.json'
    )

    x = XDL(xdl_file, platform=ChemputerPlatform)
    x.prepare_for_execution(
        graph_file=graph_file,
        interactive=False,
        equiv_reference="PPh3",
        equiv_amount="2 mol"
    )

    for i, (step_name, props) in enumerate(mitsunobu_fixture):
        step = x.steps[i]
        assert step.name == step_name
        assert type(step.context) == Context

        ref_reagent = step.context._reference_reagent.name

        if step.blueprint_spawned:
            assert ref_reagent == 'Z-Hyp-OH'
        else:
            assert ref_reagent == 'PPh3'

    check_props(xdl_object=x, prop_list=mitsunobu_fixture)

@pytest.mark.chemputer
def test_blueprint_substeps():
    """
    Checks that steps containing substeps within blueprints are resolved
    correctly.

    Checks that equivalence references are passed down from parent steps.

    From XDL1.5 onwards, Context is no longer copied down the step tree.
    A recursive look-up mechanism for any unresolved properties is used:
    if the step can't resolve a property within it's own Context, it will look
    in the parent context, and so on.

    test files:

        1. Async step inside a blueprint - async_inside_blueprint.xdl.
            - Async child (Add) uses equivalents reference as a unit.
            - Requires equivalence reference from blueprint to be passed down
                to Async and then Add.
            - Requires Add to access reagent properties from XDL (working
                context inheritance tree).

        2. Blueprint inside an Async step - blueprint_inside_async.xdl.
            - same requirements as above from the inner Add step, but this time
                the blueprint is inside Async instead of Async inside BP.

        3. Async step inside a blueprint. Async step contains a solid addition.
            - add_async_blueprint.xdl.
            - Requires Add step to have access to reagent properties from XDL
                (working context inheritance tree).

        4. Repeat step inside a blueprint - repeat_inside_blueprint.xdl.
            - same requirements as 1.

        5. Blueprint inside a Repeat step - blueprint_inside_repeat.xdl.
            - same requirements as 2.

        6. Blueprint inside a Repeat step with loop variable for hardware
            - blueprint_inside_repeat_GV_hardware.xdl.
            - Iterates over hardware and reagents and sets that same reagent
                as the equivalent reference for the blueprint.

        7. Blueprint inside a Repeat step with loop variable for reagent
            - blueprint_inside_repeat_GV.xdl.
            - Iterates over reagents and sets that same reagent as the
                equivalence reference for the blueprint.
    """

    xdl_files = [
        'async_inside_blueprint.xdl',  # 1
        'blueprint_inside_async.xdl',  # 2
        'add_async_blueprint.xdl',  # 3
        'repeat_inside_blueprint.xdl',  # 4
        'blueprint_inside_repeat.xdl',  # 5
        'blueprint_inside_repeat_GV_hardware.xdl',  # 6
        'blueprint_inside_repeat_GV.xdl'  # 7
    ]

    graph_file = os.path.join(
        FILES, 'bp_substep_graph.json'
    )

    for f in xdl_files:

        tracer = []
        xdl_file = os.path.join(FILES, f)
        generic_chempiler_test(xdl_file, graph_file, tracer)

    # test loop variable equiv references are correct
    equiv_references = ['reagent_2', 'reagent_3']
    add_steps = [s for s in tracer if s[0].__name__ == 'Add']

    for i, ref in enumerate(equiv_references):

        add_step_props = add_steps[i][1]

        # loop variables should replace equiv reference and step properties
        assert add_step_props['reagent'] == ref
        assert add_step_props['context'].equiv_reference == 'reagent_2'
        assert add_step_props['context'].equiv_amount == '10 mmol'

@pytest.mark.chemputer
def test_blueprint_hardware_mapping_error():
    """
    Checks that error is raised if hardware is not mapped
    / defined when blueprint step is used.

    Also checks that default reagents can be defined if they are in the
    XDL synthesis section.
    """
    xdl_file = os.path.join(
        FILES, 'blueprint_no_hardware_mapping.xdl'
    )
    graph_file = os.path.join(
        FILES, 'hardware_mapping.json'
    )

    with pytest.raises(BPVesselNotMappedError):
        generic_chempiler_test(xdl_file, graph_file)

@pytest.mark.chemputer
def test_blueprint_default_reagent_error():
    """
    Checks that an error is raised if a default reagent is defined in a
    blueprint, but that reagent is not defined in the Reagents section of the
    main Synthesis body.
    """
    xdl_file = os.path.join(
        FILES, 'blueprint_no_default_reagent_synthesis.xdl'
    )
    graph_file = os.path.join(
        FILES, 'hardware_mapping.json'
    )
    with pytest.raises(XDLError):
        generic_chempiler_test(xdl_file, graph_file)
