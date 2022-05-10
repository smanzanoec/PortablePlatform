from os import path
from xdl import XDL
import ChemputerAPI
import SerialLabware
from chempiler import Chempiler
from baristabotxdl import BaristabotPlatform

experiment_name = 'dihydralazine-synthesis'
simulation = True

# Directory path
root = path.abspath(path.dirname(__file__))
# Output folder for log files
output_dir = path.join(root, 'logs')

# XDL file location
xdl_file = ('dihydralazine.xdl')
# Instatiate xdl files with the respective platform  
xdl = XDL(xdl=xdl_file, platform=BaristabotPlatform)

# Generates graph and STL files from XDL file
xdl.graph(save=experiment_name)

# Graph directory location 
graph = path.join(root, 'dihydralazine.json')
# Prepare file for execution in the specifed platform
xdl.prepare_for_execution(graph_file=graph, testing=True)
# Instantiate executable file with the specified platform
xdlexe = XDL(xdl_file + 'exe',platform=BaristabotPlatform)

# Compile Chempiler, ChemputerAPI and SerialLabware
c = Chempiler(experiment_name,
              graph,
              output_dir,
              simulation=simulation,
              device_modules=[ChemputerAPI, SerialLabware])

# If simulation, remove monitor and video steps
if simulation:
    xdlexe.steps = xdlexe.steps[3:]

# Execute synthesis steps in the specified platform
xdlexe.execute(c)
