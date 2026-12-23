# External
import time
from typing import Any, Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import VESSEL_PROP_TYPE
from xdl.context import Context
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractFilterStep
from xdl.utils.logging import get_logger
from xdl.utils.misc import SanityCheck
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
)

from baristabotxdl.constants import (
    CHEMPUTER_WASTE,
    DEFAULT_CANULA_FILTER_ASPIRATION,
    DEFAULT_DISPENSE_SPEED,
    DEFAULT_MOVE_SPEED,
    REACTIONWARE_CLASSES,
)

# Relative
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CMove
from baristabotxdl.steps.steps_utility import StopStir, Transfer
from baristabotxdl.utils.execution import (
    get_last_reactionware,
    get_nearest_node,
    get_reactionware_path,
    get_solvents,
)


class Filter(ChemputerStep, AbstractFilterStep):
    """Filter contents of a cartrdige. Apply vacuum to the neighbor
    cartrdige to move the contents to the the last reactionware
    cartridge. Removes the contents, using the liquid backbone.

    Args:
        vessel (str): Filter vessel.
        filtrate_vessel(str): Destination vessel. Defaults to waste is not specified
        stir (bool): Stirs or not during filtration
        stir_speed (int): Stir RPM. Defaults to 500 RPM
        temp (int): Filtration temperature
        volume (int): Filtration volume. In baristabot this can't be specified.
        continue_heatchill (bool): continue heating after filtration is done

        path (list): Path of reactionware modules to follow, depending on the
        filtrate vessel
        waste_vessel (str): waste vessel for filtrate
        removes(bool): Number of removing steps from the last module.
        clean(bool): Specify if cleaning is necessary before extracting from the last
        cartrdige. This is to prevent tube clogging
    """

    DEFAULT_PROPS = {
        # Mandatory
        "filtrate_vessel": None,
        "stir": True,
        "stir_speed": "500 RPM",
        "temp": None,
        "volume": None,
        "continue_heatchill": False,
        "removes": True,
        "clean": True,
    }

    PROP_TYPES = {
        # Mandatory
        "vessel": VESSEL_PROP_TYPE,
        "filtrate_vessel": VESSEL_PROP_TYPE,
        "stir": bool,
        "stir_speed": float,
        "temp": float,
        "volume": float,
        "continue_heatchill": bool,
        "path": list[str],
        "waste_vessel": str,
        "time": str,
        "removes": bool,
        "clean": bool,
    }
    INTERNAL_PROPS = ["path", "waste_vessel", "clean"]

    PROP_LIMITS = {
        # Mandatory
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "temp": TEMP_PROP_LIMIT,
        "volume": VOLUME_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        vessel: VESSEL_PROP_TYPE,
        filtrate_vessel: Optional[VESSEL_PROP_TYPE] = "default",
        stir: Optional[bool] = "default",
        stir_speed: float = "default",
        temp: float = "default",
        volume: Optional[str] = "default",
        continue_heatchill: bool = "default",
        time: Optional[str] = None,
        # Internal properties
        path: list[str] = None,
        waste_vessel: Optional[str] = None,
        removes: Optional[bool] = "default",
        clean: Optional[bool] = "default",
        **kwargs,
    ) -> None:

        # Initialize cleaning solvent to avoid collector to get clogged
        self._cleaning_solvent = None
        self._cleaning_volume = 10

        # Last module in the system
        self._last_cartridge = None

        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """

        # log if cleaning is necessary
        logger = get_logger()

        # Obtain the collector vessel if not defined
        if not self._last_cartridge:
            self._last_cartridge = get_last_reactionware(graph, self.vessel)

        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(
                graph, self._last_cartridge, CHEMPUTER_WASTE
            )

        if not self.filtrate_vessel:
            self.filtrate_vessel = self.waste_vessel
            self.removes = True

        # Obtain path for contents to reach the collector
        if not self.path:
            filtrate_class = graph.nodes[self.filtrate_vessel]["class"]
            if filtrate_class in REACTIONWARE_CLASSES:
                self.path, _ = get_reactionware_path(
                    graph=graph, src=self.vessel, dest=self.filtrate_vessel
                )
            else:
                self.path, _ = get_reactionware_path(
                    graph=graph, src=self.vessel, dest=self._last_cartridge
                )

        solvents = get_solvents(graph)
        solvents.append("No cleaning!!")

        if self.clean:
            # Get appropriate answer.
            logger.info(self.name)
            logger.info(self.human_readable())

            new_solvent_index = None
            # Wait for user to give appropriate input.
            while new_solvent_index not in list(range(len(solvents))):
                print("\nFilter step details:")
                print(f"  Vessel: {self.vessel}")
                print(f"  Filtrate Vessel: {self.filtrate_vessel}")
                print("Please select the solvent for cleaning the TO_VESSEL:")
                for i, solvent in enumerate(solvents):
                    print(f"  {i}: {solvent}")

                new_solvent_index = input("Enter solvent number for TO_VESSEL: ")
                try:
                    new_solvent_index = int(new_solvent_index)
                except ValueError:
                    logger.info("Input must be number corresponding to solvent.")

            # Change step solvent.
            self._cleaning_solvent = solvents[new_solvent_index]
            if self._cleaning_solvent == "No cleaning!!":
                self._cleaning_solvent = None
                logger.info("No cleaning will be performed \n")
            else:
                logger.info(f"Solvent changed to {solvents[new_solvent_index]} \n")
            self.clean = "False"
            time.sleep(0.2)
        self._force_relink_contexts()

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        steps = [StopStir(vessel=self.vessel)]

        # Transfer module by module
        if self.path:
            for module in self.path[:-1]:
                steps.append(
                    Transfer(
                        from_vessel=module,
                        to_vessel=self.path[self.path.index(module) + 1],
                        time=self.time,
                        stir=self.stir,
                    )
                )

        filtrate_vessel = self.filtrate_vessel
        if filtrate_vessel not in (self.waste_vessel, self._last_cartridge):
            steps.append(
                CMove(
                    from_vessel=self._last_cartridge,
                    to_vessel=filtrate_vessel,
                    volume="all",
                )
            )

        # Add cleaning solvent to collector #FIXME
        if self._cleaning_solvent:
            vessel_to_clean = self.path[self.path.index(self.vessel) + 1]
            # Add solvent to vessel_to_clean
            steps.append(
                CMove(
                    from_vessel=self._cleaning_solvent,
                    to_vessel=vessel_to_clean,
                    volume=self._cleaning_volume,
                )
            )

            # Transfer to collector if not in collector
            if vessel_to_clean != self._last_cartridge:
                steps.append(
                    Transfer(
                        from_vessel=self.path[self.path.index(self.vessel) + 1],
                        to_vessel=self._last_cartridge,
                        time=self.time,
                        stir=self.stir,
                    )
                )

        # Not removing waste from the system
        if not self.removes:
            return steps

        # Remove solvent from collector
        steps.append(
            CMove(
                from_vessel=self._last_cartridge,
                to_vessel=self.waste_vessel,
                aspiration_speed=DEFAULT_CANULA_FILTER_ASPIRATION,
                move_speed=DEFAULT_MOVE_SPEED,
                dispense_speed=DEFAULT_DISPENSE_SPEED,
                volume="all",
            )
        )

        return steps

    def sanity_checks(self, graph: MultiDiGraph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        full_node = graph.nodes[self.vessel]
        return [
            SanityCheck(
                condition="can_filter" in full_node and full_node["can_filter"],
                error_msg=f"from_vessel ({self.vessel}) doesn't have\
 can_filter property == True",
            )
        ]

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get the requirements needed for this step.

        Returns:
            Dict[str, Dict[str, Any]]: Step requirements
        """

        return {"vessel": {"filter": True}}

    def _force_relink_contexts(self) -> None:
        def _relink(step: Step, parent_ctx: Context) -> None:
            if getattr(step, "context", None) is None:
                step.context = Context(parent_context=parent_ctx)
            else:
                step.context.update(parent_context=parent_ctx)
            children = getattr(step, "children", None)
            if children:
                for child in children:
                    _relink(child, step.context)

        if getattr(self, "_steps", None):
            for _step in self._steps:
                _relink(_step, self.context)
