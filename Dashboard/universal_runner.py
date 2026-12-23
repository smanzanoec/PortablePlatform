import argparse
import sys
import os

import ChemputerAPI
import SerialLabware
from chempiler import Chempiler
from xdl import XDL
from baristabotxdl import BaristabotPlatform


def main():
    parser = argparse.ArgumentParser(description="Universal Chemputer runner")
    parser.add_argument("--xdl", required=True, help="Path to XDL file")
    parser.add_argument("--graph", required=True, help="Path to graph JSON file")
    parser.add_argument("--name", required=True, help="Experiment name")
    parser.add_argument("--output", required=True, help="Output directory for logs/results")
    parser.add_argument("--simulation", action="store_true", help="Enable simulation mode")
    args = parser.parse_args()

    xdl_file = args.xdl
    graph_file = args.graph
    experiment_name = args.name
    output_dir = args.output
    simulation = bool(args.simulation)

    os.makedirs(output_dir, exist_ok=True)

    xdl = XDL(xdl=xdl_file, platform=BaristabotPlatform)
    xdl.prepare_for_execution(graph_file=graph_file, testing=simulation)

    c = Chempiler(
        experiment_code=experiment_name,
        graph_file=graph_file,
        output_dir=output_dir,
        simulation=simulation,
        device_modules=[ChemputerAPI, SerialLabware],
    )

    xdl.execute(c)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:
        print(f"Runner error: {e}", file=sys.stderr)
        sys.exit(1)
