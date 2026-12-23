import os

import pytest
from chemputerxdl.steps import Add, CleanBackbone
from xdl import XDL

from ...utils import generic_chempiler_test

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")

#####################
# Cleaning Schedule #
#####################

ALKYL_FLUOR_STEP4_CLEANING_SCHEDULE = [
    "acetonitrile",
    # Dry
    "acetonitrile",
    # AddFilterDeadVolume acetonitrile
    # 'acetonitrile',
    # Add acetonitrile
    # 'acetonitrile',
    # Dissolve acetonitrile
    # 'acetonitrile',
    # Transfer
    "acetonitrile",
    # CleanVessel
    "acetonitrile",
    "dcm",
    # HeatChill, HeatChillReturnToRT
    # FilterThrough
    "dcm",
    # Evaporate
    # Dissolve DCM
    # 'dcm',
    # FilterThrough DCM
    "dcm",
    # CleanVessel
    "dcm",
    # Transfer
    "dcm",
    "ether",
    # WashSolid
    "ether",
    # Dry
    "ether",
    "acetonitrile",
]

EXPENSIVE_SOLVENTS = ["ethyl vinyl ether"]


@pytest.mark.unit
def test_cleaning_schedule():
    """Test that cleaning scheduling algorithm works correctly."""
    xdl_f = os.path.join(FOLDER, "alkyl_fluor_step4.xdl")
    graph_f = os.path.join(FOLDER, "alkyl_fluor_step4.graphml")
    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, interactive=False)
    cleaning_solvents = [
        step.solvent for step in xdl_obj.steps if isinstance(step, CleanBackbone)
    ]
    for solvent in cleaning_solvents:
        print(solvent)
    for i in range(len(cleaning_solvents)):
        assert (
            ALKYL_FLUOR_STEP4_CLEANING_SCHEDULE[i].lower()
            == cleaning_solvents[i].lower()
        )


@pytest.mark.unit
def test_cleaning_no_solvents():
    """Test that having no solvents available doesn't cause an error."""
    xdl_f = os.path.join(FOLDER, "no_cleaning_solvents.xdl")
    graph_f = os.path.join(FOLDER, "bigrig.json")
    generic_chempiler_test(xdl_f, graph_f)


@pytest.mark.unit
def test_cleaning_no_preserved_solvents():
    """Tests that this routine does not use the expensive solvent ethyl
    vinyl ether."""

    xdl_f = os.path.join(FOLDER, "no_expensive_solvents.xdl")
    graph_f = os.path.join(FOLDER, "no_expensive_solvents.json")
    generic_chempiler_test(xdl_f, graph_f)

    xdl_obj = XDL(xdl_f)
    xdl_obj.prepare_for_execution(graph_f, interactive=False)

    for step in xdl_obj.steps:
        if isinstance(step, CleanBackbone):
            assert step.solvent not in EXPENSIVE_SOLVENTS


@pytest.mark.unit
def test_incompatible_solvents_reagents_dcm():
    """Tests whether solvents incompatible with specific reagents are
    ruled out of cleaning (if otherwise appropriate).

    In this case, cleaning solvent should be dcm for all CleanBackbone
    steps.
    """

    xdl_f_dcm = os.path.join(FOLDER, "incompatible_reagent_solvents_clean_dcm.xdl")
    graph_f_dcm = os.path.join(FOLDER, "reagent_solvents_graph.json")
    generic_chempiler_test(xdl_f_dcm, graph_f_dcm)

    x_dcm = XDL(xdl_f_dcm)
    x_dcm.prepare_for_execution(graph_f_dcm, interactive=False)

    for step in x_dcm.steps:
        if isinstance(step, CleanBackbone):
            assert step.solvent == "dcm"


@pytest.mark.unit
def test_incompatible_solvents_reagents_ether():
    """Tests whether solvents incompatible with specific reagents are
    ruled out of cleaning (if otherwise appropriate).

    In this case, the cleaning solvent should be ether for all
    CleanBackbone steps.
    """

    xdl_f_ether = os.path.join(FOLDER, "incompatible_reagent_solvents_clean_ether.xdl")
    graph_f_ether = os.path.join(FOLDER, "reagent_solvents_graph.json")
    generic_chempiler_test(xdl_f_ether, graph_f_ether)

    x_ether = XDL(xdl_f_ether)
    x_ether.prepare_for_execution(graph_f_ether, interactive=False)

    for step in x_ether.steps:
        if isinstance(step, CleanBackbone):
            assert step.solvent == "ether"


@pytest.mark.unit
def test_basic_reagents():
    """Tests whether an extra backbone cleaning step is applied after
    addition of a basic reagent.

    Two XDLs are used to test this, each identical with the exception of
    two reagents being (substrateS3 and ala) being defined as bases in
    the "_dcm_base" XDL.
    """
    xdl_f_dcm = os.path.join(FOLDER, "incompatible_reagent_solvents_clean_dcm.xdl")
    xdl_f_dcm_base = xdl_f_dcm.replace("_dcm", "_dcm_base")

    graph_f_dcm = os.path.join(FOLDER, "reagent_solvents_graph.json")

    generic_chempiler_test(xdl_f_dcm, graph_f_dcm)
    generic_chempiler_test(xdl_f_dcm_base, graph_f_dcm)

    x_dcm = XDL(xdl_f_dcm)
    x_dcm_base = XDL(xdl_f_dcm_base)

    x_dcm.prepare_for_execution(graph_f_dcm, interactive=False)
    x_dcm_base.prepare_for_execution(graph_f_dcm, interactive=False)

    non_base_cleans = [
        step for k, step in enumerate(x_dcm.steps) if isinstance(step, CleanBackbone)
    ]
    base_cleans = [
        step
        for k, step in enumerate(x_dcm_base.steps)
        if isinstance(step, CleanBackbone)
    ]
    assert len(base_cleans) == len(non_base_cleans) + 2

    reagents = ["substrateS3", "ala", "pip", "dcm"]

    for reagent_id in reagents:
        addition_step_non_base = [
            k
            for k, step in enumerate(x_dcm.steps)
            if isinstance(step, Add) and step.reagent == reagent_id
        ][0]
        addition_step_base = [
            k
            for k, step in enumerate(x_dcm_base.steps)
            if isinstance(step, Add) and step.reagent == reagent_id
        ][0]
        post_cleans_base = len(
            [
                k
                for k, step in enumerate(x_dcm_base.steps)
                if isinstance(step, CleanBackbone) and k > addition_step_base
            ]
        )
        post_cleans_non_base = len(
            [
                k
                for k, step in enumerate(x_dcm.steps)
                if isinstance(step, CleanBackbone) and k > addition_step_non_base
            ]
        )
        if reagent_id in ["pip", "ala"]:
            assert post_cleans_base == post_cleans_non_base + 2
        else:
            assert post_cleans_base == post_cleans_non_base + 1
