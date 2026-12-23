import os

import pytest
from chemputerxdl.executor.constants import TRANSFER_ALL_VOLUME_FACTOR
from chemputerxdl.steps import Transfer
from xdl import XDL

HERE = os.path.abspath(os.path.dirname(__file__))
FOLDER = os.path.join(HERE, "..", "files")


@pytest.mark.unit
def test_add_all_volumes():
    xdl_obj = XDL(os.path.join(FOLDER, "add_all_volumes.xdl"))
    xdl_obj.prepare_for_execution(os.path.join(FOLDER, "bigrig.json"), testing=True)
    volumes = [
        15 * TRANSFER_ALL_VOLUME_FACTOR,
        15 * TRANSFER_ALL_VOLUME_FACTOR,
        100,
    ]
    i = 0
    for step in xdl_obj.steps:
        if isinstance(step, Transfer):
            assert volumes[i] == step.volume
            i += 1
