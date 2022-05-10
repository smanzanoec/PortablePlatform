import sys
import ChemputerAPI
from chempiler import Chempiler

c = Chempiler(
    graph_file=sys.argv[1],
    experiment_code='test',
    output_dir='test_output',
    simulation=True,
    device_modules=[ChemputerAPI]
)
