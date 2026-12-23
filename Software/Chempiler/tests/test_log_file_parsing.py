import os

import pytest

from chempiler.tools.logging import parse_xdl_step_times_from_logs

HERE = os.path.abspath(os.path.dirname(__file__))
TEST_FILES = os.path.join(HERE, "test_files")


@pytest.mark.unit
def test_parse_xdl_step_times_from_logs():
    test_f = os.path.join(TEST_FILES, "Chemify146_Reductive_amination_info.log")
    parse_xdl_step_times_from_logs(test_f)
