"""
.. module:: baristabotxdl.platform
    :platforms: Unix, Windows
    :synopsis: Baristabot XDL abstraction of the Chempiler

"""

import logging
from typing import Optional, Union

from networkx.classes import MultiDiGraph
from xdl import XDL
from xdl.platforms import AbstractPlatform
from xdl.utils import schema

from baristabotxdl.steps.collection import STEP_OBJ_DICT
from baristabotxdl.executor import BaristabotExecutor
from baristabotxdl.graphgen import graph_from_template
from baristabotxdl.localisation import HUMAN_READABLE_STEPS


class BaristabotPlatform(AbstractPlatform):
    @property
    def step_library(self) -> dict:
        """Returns the library of steps in the platform.

        Returns:
            Dict: Step library
        """

        return STEP_OBJ_DICT

    @property
    def executor(self) -> BaristabotExecutor:
        """Get the executor of the platform.

        Returns:
            BaristabotExecutor: BaristabotExecutor
        """

        return BaristabotExecutor

    def graph(
        self,
        xdl_obj: XDL,
        template: Optional[str] = None,
        save: Optional[str] = None,
    ) -> dict:
        """Get the graph associated with this platform.

        Args:
            xdl_obj (XDL): XDL object

            template (Optional[str], optional): Graph template.
                                                Defaults to None.

            save (Optional[str], optional): Save a new graph template.
                                            Defaults to None.

        Returns:
            Dict: Graph created from template
        """

        return graph_from_template(
            xdl_obj,
            template=template,
            save=save,
        )

    @property
    def schema(self) -> str:
        """Get the XDL schema.

        Returns:
            str: Schema
        """

        return schema.generate_schema(STEP_OBJ_DICT)

    @property
    def localisation(self) -> list[str]:
        """Get the localisation languages for all Chemputer XDL steps.

        Returns:
            List[str]: Localisations
        """

        return HUMAN_READABLE_STEPS

    @staticmethod
    def get_graph(graph_file: Union[str, dict], device_modules=None) -> MultiDiGraph:
        """Given a path to a graph file or a dict containing graph in
        same format as JSON file, load and return networkx MultiDiGraph
        object.

        Args:
            graph_file (Union[str, Dict]): Path to graph file.
                May be GraphML file, JSON file with graph in node link format,
                or dict containing graph in same format as JSON file.

        Returns:
            MultiDiGraph: Loaded graph.
        """
        from chempiler import ChempilerGraph

        if not device_modules:
            import ChemputerAPI

            device_modules = [ChemputerAPI]
        return ChempilerGraph(
            graph_file,
            logger=logging.getLogger(),
            device_modules=device_modules,
            simulation=True,
        )
