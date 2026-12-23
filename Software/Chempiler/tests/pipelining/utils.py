import os

import ChemputerAPI
import pytest
import SerialLabware

from chempiler import Chempiler, ChempilerError

#: Just to optimize tests cache chempiler instances so they don't need to be
#: reinstantiated for every test.
CACHE = {}


class PipelineTestContainer:
    """Class to contain a test of Chempiler synchronized pump / valve movements
    during a move command.
    """

    def __init__(
        self,
        name,
        graph,
        params,
        pipeline,
    ):
        self.name = name
        self.graph = graph
        self.graph_basename = os.path.basename(self.graph)
        self.params = params
        self.pipeline = pipeline

    def get_chempiler(self):
        if self.graph not in CACHE:
            CACHE[self.graph] = Chempiler(
                experiment_code="test_suite",
                graph_file=self.graph,
                output_dir=".",
                simulation=True,
                device_modules=[ChemputerAPI, SerialLabware],
            )
        return CACHE[self.graph]

    def run(self):
        c = self.get_chempiler()
        print(
            "Pipeline Test: ", self.name, "\t", self.graph_basename, "\t", self.params
        )
        if self.pipeline == "error":
            with pytest.raises(ChempilerError):
                c.move(**self.params)
        else:
            pipelined_steps = c.move(**self.params)
            try:
                assert len(pipelined_steps) == len(self.pipeline)
                for i, step_group in enumerate(pipelined_steps):
                    correct_step_group = self.pipeline[i]
                    assert len(step_group) == len(correct_step_group)
                    for j, step in enumerate(step_group):
                        correct_step = correct_step_group[j]
                        assert step[0].name == correct_step[0]
                        assert step[1]["cmd"] == correct_step[1]["cmd"]
                        for item in ["volume", "speed"]:
                            if item in correct_step[1]:
                                assert item in step[1]
                                assert step[1][item] == correct_step[1][item]
            except AssertionError as e:
                for step_group in pipelined_steps:
                    for step in step_group:
                        print(step[0].name, step[1])
                    print("\n")
                print("Failed on:", self.name)
                print("Failed params:", self.params)
                raise e


def PipelineTest(
    name,
    graph,
    params,
    pipeline,
):
    test = PipelineTestContainer(
        name=name,
        graph=graph,
        params=params,
        pipeline=pipeline,
    )
    return lambda: test.run()
