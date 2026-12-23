import os
import pytest

try:
    from ..utils import generic_chempiler_test
except ModuleNotFoundError:
    pass

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, '..', 'files')
JSON_FOLDER = os.path.join(FOLDER, 'xdl_jsons')

@pytest.mark.chemputer
def test_lidocaine():
    generic_chempiler_test(
        os.path.join(FOLDER, 'lidocaine.xdl'),
        os.path.join(FOLDER, 'lidocaine_graph.json')
    )

@pytest.mark.chemputer
def test_dmp():
    generic_chempiler_test(
        os.path.join(FOLDER, 'DMP.xdl'),
        os.path.join(FOLDER, 'DMP_graph.json')
    )

@pytest.mark.chemputer
def test_dmp_with_parameters():
    generic_chempiler_test(
        os.path.join(FOLDER, 'DMP_with_parameters.xdl'),
        os.path.join(FOLDER, 'DMP_graph.json')
    )

@pytest.mark.chemputer
def test_dmp_with_parameters_no_param_prefix():
    generic_chempiler_test(
        os.path.join(FOLDER, 'DMP_with_parameters_no_param_prefix.xdl'),
        os.path.join(FOLDER, 'DMP_graph.json')
    )

# Removed as not easy to convert a graphml graph to SL2
# @pytest.mark.chemputer
# def test_alkyl_fluor():
#     generic_chempiler_test(
#         os.path.join(FOLDER, 'AlkylFluor.xdl'),
#         os.path.join(FOLDER, 'AlkylFluor_graph.graphml')
#     )

@pytest.mark.chemputer
def test_orgsyn_v83p0184a():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v83p0184a.xdl'),
        os.path.join(FOLDER, 'orgsyn_v83p0184a_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v83p0193():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v83p0193.xdl'),
        os.path.join(FOLDER, 'orgsyn_v83p0193_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v80p0129():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v80p0129.xdl'),
        os.path.join(FOLDER, 'orgsyn_v80p0129_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v88p0152_a():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v88p0152_a.xdl'),
        os.path.join(FOLDER, 'orgsyn_v88p0152_a_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v81p0262():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v81p0262.xdl'),
        os.path.join(FOLDER, 'orgsyn_v81p0262_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v87p0016():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v87p0016.xdl'),
        os.path.join(FOLDER, 'orgsyn_v87p0016_graph.json')
    )

# @pytest.mark.chemputer
def test_orgsyn_v90p0251():
    generic_chempiler_test(
        os.path.join(FOLDER, 'orgsyn_v90p0251.xdl'),
        os.path.join(FOLDER, 'orgsyn_v90p0251_graph.json')
    )

@pytest.mark.chemputer
def test_repeat_until_done():
    generic_chempiler_test(
        os.path.join(FOLDER, 'repeat_until_done_basic.xdl'),
        os.path.join(FOLDER, 'Mitsunobu_graph.json')
    )


"""
XDL from JSON tests.
"""

@pytest.mark.chemputer
def test_lidocaine_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'lidocaine.json'),
        os.path.join(FOLDER, 'lidocaine_graph.json')
    )

@pytest.mark.chemputer
def test_dmp_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'DMP.json'),
        os.path.join(FOLDER, 'DMP_graph.json')
    )

@pytest.mark.chemputer
def test_dmp_with_parameters_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'DMP_with_parameters.json'),
        os.path.join(FOLDER, 'DMP_graph.json')
    )
@pytest.mark.chemputer
def test_orgsyn_v83p0184a_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'orgsyn_v83p0184a.json'),
        os.path.join(FOLDER, 'orgsyn_v83p0184a_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v83p0193_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'orgsyn_v83p0193.json'),
        os.path.join(FOLDER, 'orgsyn_v83p0193_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v80p0129_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'orgsyn_v80p0129.json'),
        os.path.join(FOLDER, 'orgsyn_v80p0129_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v88p0152_a_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'orgsyn_v88p0152_a.json'),
        os.path.join(FOLDER, 'orgsyn_v88p0152_a_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v81p0262_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'orgsyn_v81p0262.json'),
        os.path.join(FOLDER, 'orgsyn_v81p0262_graph.json')
    )

@pytest.mark.chemputer
def test_orgsyn_v87p0016_from_json():
    generic_chempiler_test(
        os.path.join(JSON_FOLDER, 'orgsyn_v87p0016.json'),
        os.path.join(FOLDER, 'orgsyn_v87p0016_graph.json')
    )

# @pytest.mark.chemputer
# def test_orgsyn_v90p0251_from_json():
#     generic_chempiler_test(
#         os.path.join(JSON_FOLDER, 'orgsyn_v90p0251.json'),
#         os.path.join(FOLDER, 'orgsyn_v90p0251_graph.json')
#     )
