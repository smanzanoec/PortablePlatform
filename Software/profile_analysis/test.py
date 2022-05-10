import os
from profile_analysis import *


# XDL file to extract steps
xdl_file = 'nardil-baristabot-sl2.xdl'
# Get exp names
# Generate xdl obj
xdl_obj = get_xdl_obj(xdl_file)
# Find all log files
log_files = [file for file in os.listdir() if '.tsv' in file]
# Sort log_files
log_files.sort()
# Find all pressure files
pressure_files = [file for file in os.listdir() if 'BME280Sensor.csv' in file]
# Get exp names
exp_names = []
for log_file in log_files:
    log_file = log_file.removesuffix('_step_durations.tsv')
    exp_names.append(log_file)
# Sort exp_names
exp_names.sort()

# # Generate all graphs and excel files
graph_file_generator(xdl_obj, log_files, pressure_files, change=None)

standard_file = 'Standard.xlsx'

standards_names = ['SMZ2-059-nardil','SMZ2-061-nardil','SMZ2-065-nardil']

generate_standard(xdl_obj, standards_names)

calculate_w_distance(exp_names, xdl_obj, standard_file, plot=True)
