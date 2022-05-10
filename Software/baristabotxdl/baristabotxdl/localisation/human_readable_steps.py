import os
import json

HERE = os.path.abspath(os.path.dirname(__file__))

def read_localisation_file(f):
    with open(f, encoding='utf-8') as fd:
        step_localisations = json.load(fd)

    return step_localisations

def load_localisations():
    steps_utility = os.path.join(HERE, 'steps_utility')
    steps_synthesis = os.path.join(HERE, 'steps_synthesis')
    steps_base = os.path.join(HERE, 'steps_base')

    localisations = {}
    for folder in [steps_utility, steps_synthesis, steps_base]:
        for f in os.listdir(folder):
            f_path = os.path.join(folder, f)
            localisations.update(read_localisation_file(f_path))

    return localisations


HUMAN_READABLE_STEPS = load_localisations()
