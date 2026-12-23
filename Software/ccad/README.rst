About
=====

ccad is the backend Python module for ChemCAD
(https://gitlab.com/croningroup/reactionware/chemcad). It is the ChemCAD API and
performs all the calculations and rendering. ChemCAD is a GUI for this
module, and you can use ccad without the GUI.

BaristaBot uses ccad to generate reactionware cartridge geometry.

Requirements
============

* Python 3.6 or newer. PortablePlatform uses Python 3.12.
* uv (https://docs.astral.sh/uv/)
* numpy, scipy, and solidpython

``solidpython`` imports ``pkg_resources``, so PortablePlatform installs ``setuptools<81``.

Install
=======

PortablePlatform installs this package from ``Software/wheels``::

    ./install.sh

To rebuild the wheel from this folder::

    uv build --out-dir ../wheels

To install this source tree into the PortablePlatform virtualenv::

    uv pip install --python ../../.venv/bin/python -e .

ChemCAD installation instructions remain at https://gitlab.com/croningroup/reactionware/chemcad.

License
=======

AGPL-3.0. See ``LICENSE.txt``.
