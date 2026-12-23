import os
from distutils.core import setup

from setuptools import find_packages

HERE = os.path.abspath(os.path.dirname(__file__))


def get_json_files(folder):
    """Get all .json files in given folder recursively."""
    jsons = []
    for json_file in os.listdir(folder):
        f_path = os.path.join(folder, json_file)
        if os.path.isdir(f_path):
            jsons.extend(get_json_files(f_path))

        elif json_file.endswith(".json"):
            jsons.append(f_path)

    return jsons


def get_localisation_files():
    """Get all localisation .json files for package_data."""
    files = get_json_files(os.path.join(HERE, "baristabotxdl", "localisation"))
    return [f.split(f"baristabotxdl{os.sep}")[1] for f in files]


setup(
    name="baristabotxdl",
    version="0.1.1",
    description="Bindings for Baristabot to XDL.",
    author="Cronin Group",
    author_email="sebastian.manzano@glasgow.ac.uk",
    packages=find_packages(),
    package_data={
        "baristabotxdl": get_localisation_files()
        + [
            f"graphgen{os.sep}template.json",
        ]
    },
    include_package_data=True,
    install_requires=[
        "networkx>=2",
        "appdirs>=1",
        "termcolor>=1",
    ],
)
