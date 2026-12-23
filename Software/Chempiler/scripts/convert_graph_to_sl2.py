import json
import os
import sys

CLASS_CONVERSIONS = {
    "IKARV10": "RV10Rotovap",
    "C3000": "C3000SyringePump",
    "CVC3000": "CVC3000VacuumPump",
    "JULABOCF41": "CF41Chiller",
    "IKARETControlVisc": "RETControlViscHotplate",
    "IKARCTDigital": "RCTDigitalHotplate",
    "IKAmicrostar75": "Microstar75Stirrer",
    "Huber": "PetiteFleurChiller",
    "RZR_2052": "RZR2052ControlStirrer",
    "HeiTORQUE_100": "HeiTorque100PrecisionStirrer",
}


def convert_graph_to_sl2(graph_file):
    with open(graph_file) as fd:
        graph = json.load(fd)

    for node in graph["nodes"]:
        if node["class"] in CLASS_CONVERSIONS:
            node["class"] = CLASS_CONVERSIONS[node["class"]]
        if "connection_mode" not in node:
            node["connection_mode"] = "tcpip"
        if "address" not in node:
            node["address"] = ""

    with open(graph_file, "w") as fd:
        json.dump(graph, fd, indent=2)


def main():
    if len(sys.argv) == 2:
        f = sys.argv[1]
        if os.path.isdir(f):
            for file_name in os.listdir(f):
                file_path = os.path.join(f, file_name)
                if file_path.endswith(".json"):
                    convert_graph_to_sl2(file_path)
        else:
            convert_graph_to_sl2(sys.argv[1])

    else:
        print(
            "Pass graph file as parameter i.e.\
`python convert_graph_to_sl2.py /path/to/graph.json`"
        )


if __name__ == "__main__":
    main()
