import os

HERE = os.path.dirname(os.path.abspath(__file__))
GRAPH_FILES = os.path.join(HERE, "graph_files")

ORGSYN_V83P0193_GRAPH = os.path.join(GRAPH_FILES, "orgsyn_v83p0193_graph.json")
DISCOVERY_GRAPH = os.path.join(GRAPH_FILES, "discovery_graph.json")
DMP_GRAPH = os.path.join(GRAPH_FILES, "DMP_graph_test.json")
ALKYL_FLUOR_GRAPH = os.path.join(GRAPH_FILES, "AlkylFluor_full.graphml")
AF_RBF_GRAPH = os.path.join(GRAPH_FILES, "AF-4-Tr-RBF.graphml")
HECK_GRAPH = os.path.join(GRAPH_FILES, "heck.json")
CHEMIFY111_GRAPH = os.path.join(GRAPH_FILES, "chemify111.json")
ORGSYN_V86P0194_B_GRAPH = os.path.join(GRAPH_FILES, "orgsyn_v86P0194_step_b.json")
LIPO_GRAPH = os.path.join(GRAPH_FILES, "lipo_graph3.json")


class GraphFiles:
    orgsyn_v83p0193 = ORGSYN_V83P0193_GRAPH
    discovery = DISCOVERY_GRAPH
    dmp = DMP_GRAPH
    alkyl_fluor = ALKYL_FLUOR_GRAPH
    af_rbf = AF_RBF_GRAPH
    heck = HECK_GRAPH
    chemify111 = CHEMIFY111_GRAPH
    orgsyn_v86p0194_step_b = ORGSYN_V86P0194_B_GRAPH
    lipo = LIPO_GRAPH
