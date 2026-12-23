import argparse
import os

import ChemputerAPI
from chempiler import Chempiler
from xdl import XDL


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("xdl_file", type=str)
    parser.add_argument("graph_file", type=str)
    parser.add_argument("--interactive", action="store_true")
    args = parser.parse_args()

    if not os.path.exists(args.xdl_file):
        raise FileNotFoundError(f"Can't find xdl file '{args.xdl_file}'.")

    if not os.path.exists(args.graph_file):
        raise FileNotFoundError(f"Can't find graph file '{args.graph_file}'.")

    xdl_obj = XDL(args.xdl_file)
    xdl_obj.prepare_for_execution(args.graph_file, interactive=args.interactive)

    chempilier_obj = Chempiler(
        experiment_code="test",
        output_dir=".",
        graph_file=args.graph_file,
        simulation=True,
        device_modules=[ChemputerAPI],
    )

    xdl_obj.execute(chempilier_obj)


if __name__ == "__main__":
    main()
