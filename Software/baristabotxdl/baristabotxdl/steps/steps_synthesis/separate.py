import math
import time
from typing import Any, Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import REAGENT_PROP_TYPE, VESSEL_PROP_TYPE
from xdl.context import Context
from xdl.errors import XDLError
from xdl.steps import Async, Await
from xdl.steps.base_steps import Step
from xdl.steps.templates import AbstractSeparateStep
from xdl.utils.logging import get_logger
from xdl.utils.misc import SanityCheck
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    SEPARATION_PRODUCT_PHASE_PROP_LIMIT,
    SEPARATION_PURPOSE_PROP_LIMIT,
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
)

from baristabotxdl.constants import (
    CHEMPUTER_WASTE,
    DEFAULT_BEFORE_PURGE_TIME,
    DEFAULT_CANULA_FILTER_ASPIRATION,
    DEFAULT_CLEAN_BACKBONE_SEPARATE,
    DEFAULT_CLEAN_BACKBONE_VOLUME,
    DEFAULT_CLEANING_SEPARATION_REPEAT_TIMES,
    DEFAULT_CLEANING_SEPARATION_STIR_TIME,
    DEFAULT_CLEANING_SEPARATION_VOLUME,
    DEFAULT_DISPENSE_THROUGH_SPEED,
    DEFAULT_FLUSH_TUBE_SEPARATOR,
    DEFAULT_SOLVENT_SEPARATOR,
    DEFAULT_STIR_TIME_CLEANING,
    PORT_PROP_TYPE,
)
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CSwitchPump, CSwitchStirrer, CSwitchVacuum
from baristabotxdl.steps.steps_base.general import CMove
from baristabotxdl.steps.steps_synthesis import CleanVessel, Filter
from baristabotxdl.steps.steps_synthesis.add import Add
from baristabotxdl.steps.steps_utility import (
    CleanBackbone,
    FlushTubing,
    SeparatePhases,
    Wait,
)
from baristabotxdl.utils.execution import (
    get_buffer_flask,
    get_last_reactionware,
    get_nearest_node,
    get_pneumatic_controller,
    get_solvents,
    graph_flasks,
   )
from baristabotxdl.utils.prop_limits import PORT_PROP_LIMIT


class Separate(ChemputerStep, AbstractSeparateStep):
    """Extract contents of from_vessel using given amount of given solvent.
    NOTE: If repeats > 1, to_vessel/to_port must be capable of giving
    and receiving material.

    Args:
        purpose (str): 'extract' or 'wash'. Used in iter_vessel_contents.
        from_vessel (str): Vessel name with contents to be separated.
        from_port (str): from_vessel port to use.
        separation_vessel (str): Separation vessel name.
        to_vessel (str): Vessel to send product phase to.
        to_port (str): to_vessel port to use.
        solvent (str): Solvent to extract with.
        solvent_volume (float): Volume of solvent to extract with.
        product_phase (str): 'bottom' if product is in bottom phase, 'top' if
            product is in top phase.
        through (str): Optional. Chemical to transfer product phase through
            on way to to_vessel.
        through_cartridge (str): Optional. Node name of cartridge to transfer
            product phase through on way to to_vessel. Supplied internally if
            through is given.
        stir_speed (float): Optional. Stirring speed for fast
            stirring step (slow stirring currently uses default in
            xdl/constants.py),
        stir_time (float): Time spent stirring.
        settling_time (float): Optional. Time to allow for phase separation
            after stirring.
        repeats (int): Number of separations to perform.
        waste_phase_to_vessel (str): Vessel to send waste phase to.
        waste_phase_to_port (str): waste_phase_to_vessel port to use.
        waste_vessel (str): Given internally. Vessel to send waste to.
        high_conductivty_phase (str): Optional. Possible values are either
            'top' or 'bottom'. Defines the expected sign of conductivity
            change at the phase boundary.
        safe_mode (bool): Optional. Default: True. A sepration whose to_vessel
            is not the separator will collect the bottom phase in a buffer
            insted of directly sending it on before the phase change was
            detected. When set to False, bottom phase is non-recoverable.
    """

    DEFAULT_PROPS = {
        "solvent_volume": "30 mL",
        "remove_dead_volume": True,
        "stir_speed": "600 RPM",
        "stir_time": "3 min",
        "settling_time": "5 min",
        "solvent": None,
        "through": None,
        "from_port": None,
        "to_port": None,
        "waste_phase_to_vessel": None,
        "waste_phase_to_port": None,
        "repeats": 1,
        "high_conductivity_phase": None,
        "safe_mode": True,
    }

    PROP_TYPES = {
        # Mandatory
        "purpose": str,
        "product_phase": str,
        "from_vessel": VESSEL_PROP_TYPE,
        "separation_vessel": VESSEL_PROP_TYPE,
        "to_vessel": VESSEL_PROP_TYPE,
        "waste_phase_to_vessel": VESSEL_PROP_TYPE,
        "solvent": REAGENT_PROP_TYPE,
        "solvent_volume": float,
        "through": str,
        "repeats": int,
        "stir_time": float,
        "stir_speed": float,
        "settling_time": float,
        "from_port": PORT_PROP_TYPE,
        "to_port": PORT_PROP_TYPE,
        "waste_phase_to_port": PORT_PROP_TYPE,
        "remove_dead_volume": bool,
        "waste_vessel": str,
        "buffer_flasks": list[str],
        "through_cartridge": str,
        "waste_phase_to_vessel_to_use": str,
        "high_conductivity_phase": str,
        "safe_mode": bool,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
        "last_cartridge": str,
        "pneumatic_controller_to_vessel": str,
        "pneumatic_controller_to_vessel_port": str,
    }

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
        "pneumatic_controller_to_vessel",
        "pneumatic_controller_to_vessel_port",
        "waste_vessel",
        "waste_phase_to_vessel_to_use",
        "buffer_flasks",
        "through_cartridge",
        "last_cartridge",
    ]

    PROP_LIMITS = {
        "purpose": SEPARATION_PURPOSE_PROP_LIMIT,
        "from_port": PORT_PROP_LIMIT,
        "to_port": PORT_PROP_LIMIT,
        "waste_phase_to_port": PORT_PROP_LIMIT,
        "solvent_volume": VOLUME_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "stir_time": TIME_PROP_LIMIT,
        "settling_time": TIME_PROP_LIMIT,
        "product_phase": SEPARATION_PRODUCT_PHASE_PROP_LIMIT,
    }

    def __init__(
        self,
        # Mandatory
        purpose: str,
        product_phase: bool,
        from_vessel: str,
        separation_vessel: str,
        to_vessel: str,
        waste_phase_to_vessel: Optional[str] = "default",
        solvent: Optional[str] = "default",
        solvent_volume: Optional[float] = "default",
        through: Optional[str] = "default",
        repeats: Optional[int] = "default",
        stir_time: Optional[float] = "default",
        stir_speed: Optional[float] = "default",
        settling_time: Optional[float] = "default",
        from_port: Optional[str] = "default",
        to_port: Optional[str] = "default",
        waste_phase_to_port: Optional[str] = "default",
        remove_dead_volume: Optional[bool] = "default",
        high_conductivity_phase: Optional[str] = "default",
        safe_mode: Optional[bool] = "default",
        # Internal properties
        last_cartridge: str = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        pneumatic_controller_to_vessel: str = None,
        pneumatic_controller_to_vessel_port: str = None,
        waste_vessel: Optional[str] = None,
        waste_phase_to_vessel_to_use: Optional[str] = None,
        buffer_flasks: Optional[list[str]] = None,
        through_cartridge: Optional[str] = None,
        **kwargs,
    ) -> None:

        if buffer_flasks is None:
            buffer_flasks = [None, None]

        # Initialize cleaning solvent to avoid collector to get clogged
        self._cleaning_solvent = None

        # Clean the separator for future separations
        self._cleaning_solvent_separator = None

        # Flag for cleaning vessel once, if separation has multiple washes
        self._cleaned = False

        # Buffer flask
        self._buffer_flask = False

        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for exection.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check

        Raises:
            XDLError: Buffer flasks required greater than those available in
                        the graph.
        """
        logger = get_logger()

        self._cleaned = False

        if any(self.from_vessel == flask for flask in graph_flasks(graph)):
            self._buffer_flask = True
        
        if not self.last_cartridge:
            self.last_cartridge = get_last_reactionware(graph, self.from_vessel)

        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph)
        
        if not self.pneumatic_controller_to_vessel:
            (
                self.pneumatic_controller_to_vessel,
                self.pneumatic_controller_to_vessel_port,
            ) = get_pneumatic_controller(graph, self.to_vessel)

        # Obtain buffer flasks if not defined
        if not self.buffer_flasks[0]:
            self.buffer_flasks = get_buffer_flask(
                graph, self.separation_vessel, return_single=False
            )
            # Make sure list always has at least two elements. None buffer flask
            # is raised later, let it pass here.
            if len(self.buffer_flasks) == 1:
                self.buffer_flasks.append(None)

        # Obtain the waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(
                graph, self.separation_vessel, CHEMPUTER_WASTE
            )

        self.waste_phase_to_vessel_to_use = self.waste_phase_to_vessel
        if not self.waste_phase_to_vessel_to_use and self.waste_vessel:
            self.waste_phase_to_vessel_to_use = self.waste_vessel

        # Get total number of buffer flasks present
        n_buffer_flasks = len([buf for buf in self.buffer_flasks if buf is not None])

        # Raise error if there is not enough buffer flasks present
        if n_buffer_flasks < self.buffer_flasks_required:
            raise XDLError(
                f"{self.buffer_flasks_required} buffer flasks required but\
                    {n_buffer_flasks} buffer flasks found in graph."
            )

        # Split the separations if required
        self.split_separations_if_necessary(graph)

        # If not specified, determine which phase is high-conduvtivity
        # assuming that the product phase is organic and that the aquouse
        # phase is more conductive than the organic phase.
        if self.high_conductivity_phase is None:
            if self.product_phase == "top":
                self.high_conductivity_phase = "bottom"
            else:
                self.high_conductivity_phase = "top"

        solvents = get_solvents(graph=graph)

        if not self._cleaning_solvent:
            logger.info("Cleaning solvent:")
            logger.info(self.name)
            logger.info(self.human_readable())

            new_solvent_index = None
            # Wait for user to give appropriate input.
            while new_solvent_index not in list(range(len(solvents))):
                print("\nSeparate step details:")
                print(f"  Purpose: {self.purpose}")
                print(f"  Solvent: {self.solvent}")
                print(f"  Repeats: {self.repeats}")
                print("Please select the solvent for cleaning the COLLECTOR:")
                for i, solvent in enumerate(solvents):
                    print(f"  {i}: {solvent}")

                new_solvent_index = input("Enter solvent number for COLLECTOR: ")
                try:
                    new_solvent_index = int(new_solvent_index)
                except ValueError:
                    logger.info("Input must be number corresponding to solvent.")
            # Change step solvent.
            self._cleaning_solvent = solvents[new_solvent_index]
            logger.info(f"Solvent changed to {solvents[new_solvent_index]}\n")
            time.sleep(0.2)

        if not self._cleaning_solvent_separator:
            logger.info("Cleaning separator solvent:")
            logger.info(self.name)
            logger.info(self.human_readable())

            new_solvent_index = None
            # Wait for user to give appropriate input.
            while new_solvent_index not in list(range(len(solvents))):
                print("\nSeparate step details:")
                print(f"  Purpose: {self.purpose}")
                print(f"  Solvent: {self.solvent}")
                print(f"  Repeats: {self.repeats}")
                print("Please select the solvent for cleaning the SEPARATOR:")
                for i, solvent in enumerate(solvents):
                    print(f"  {i}: {solvent}")

                new_solvent_index = input("Enter solvent number for SEPARATOR: ")
                try:
                    new_solvent_index = int(new_solvent_index)
                except ValueError:
                    logger.info("Input must be number corresponding to solvent.")
            # Change step solvent.
            self._cleaning_solvent_separator = solvents[new_solvent_index]
            logger.info(f"Solvent changed to {solvents[new_solvent_index]}\n")
            time.sleep(0.2)
        # Update context of steps
        self._force_relink_contexts()

    def split_separations_if_necessary(self, graph: MultiDiGraph):
        """If solvent volume is greater than the separator max volume
        split the separation into multiple smaller separations.

        Args:
            graph (MultiDiGraph): Chemputer graph to check
        """

        # Get maximum volume of the separator
        separator_max_volume = graph.nodes[self.separation_vessel]["max_volume"]

        # Solvent needed greater than separator volume
        if self.solvent_volume and self.solvent_volume > separator_max_volume:
            # Calculate number of separations needed
            self.repeats = math.ceil(self.solvent_volume / separator_max_volume)

            # Set volume accordingly
            self.solvent_volume = self.solvent_volume / self.repeats

    @property
    def dead_volume_target(self) -> Optional[str]:
        """Get the target of the dead volume removal.

        Returns:
            Optional[str]: Waste vessel or None
        """

        return self.waste_vessel if self.remove_dead_volume else None

    def get_steps(self) -> list[Step]:
        """It may seem mental having this many methods with lots of
        duplicate code but the condensed version with lots of if
        statements for different scenarios was took too long to see what
        was going on. Better just to have clear routines for every
        scenario.

        Raises:
            XDLError: Invalid purpose for the step given

        Returns:
            List[Step]: List of XDL steps to execute
        """
        # Set separations to 1 if not defined
        if not self.repeats:
            self.repeats = 1

        # Set location of waste phase in this variable, so that it can be used
        # to add a Transfer step at the end to waste_phase_to_vessel
        self._waste_phase_in_buffer = None

        # More than one separation required
        if self.repeats > 1:
            # Get wash steps
            if self.purpose == "wash":
                steps = self._get_multi_wash_steps()
                steps.extend(self._get_wash_steps())
                return steps

            # Get extract steps
            elif self.purpose == "extract":
                steps = self._get_multi_extract_steps()
                steps.extend(self._get_wash_steps())
                return steps

            # Purpose not recognised
            raise XDLError(
                'Invalid purpose given to Separate step.\nValid\
                purposes: "wash" or "extract"'
            )

        # Get default steps
        else:
            steps = self._get_single_separation_steps()
            steps.extend(self._get_wash_steps())
            return steps

    #################################
    # Separation Routine Components #
    #################################

    def _get_rinse_steps(self) -> list[Step]:
        """Wash residues from filters."""
        steps = []
        if self._cleaning_solvent and not self._buffer_flask:
            # Add _cleaning_solvent to to_vessel
            steps.append(
                CMove(
                    from_vessel=self._cleaning_solvent,
                    to_vessel=self.from_vessel,
                    volume=DEFAULT_CLEANING_SEPARATION_VOLUME,
                    aspiration_speed=DEFAULT_CANULA_FILTER_ASPIRATION,
                )
            )
            # Transfer everything to collector
            steps.append(
                Filter(
                    vessel=self.from_vessel,
                    filtrate_vessel=self.last_cartridge,
                    clean="False",
                    removes=False,
                )
            )
            # Move from from_vessel to separation_vessel
            steps.append(
                CMove(
                    from_vessel=self.last_cartridge,
                    from_port=self.from_port,
                    to_vessel=self.separation_vessel,
                    volume="all",  # FIXME! Volume tracking
                    aspiration_speed=DEFAULT_CANULA_FILTER_ASPIRATION,
                )
            )
            steps.append(FlushTubing(to_vessel=self.separation_vessel))

            return steps
        else:
            return []

    def _get_wash_steps(self) -> list[Step]:
        """Clean separator."""

        if self._cleaning_solvent_separator:
            # Clean separation vessel
            steps = [
                CleanVessel(
                    vessel=self.separation_vessel,
                    solvent=self._cleaning_solvent_separator,
                    stir_time=DEFAULT_CLEANING_SEPARATION_STIR_TIME,
                    volume=DEFAULT_CLEANING_SEPARATION_VOLUME,
                    repeats=DEFAULT_CLEANING_SEPARATION_REPEAT_TIMES,
                )
            ]

            return steps
        else:
            return []

    def _get_initial_reaction_mixture_transfer_step(self) -> list[Step]:
        """Transfer reaction mixture to separator.

        Returns:
            List[Step]: Transfer steps
        """

        steps = []

        # from_vessel is not the separation vessel
        if self._buffer_flask:
            steps.append(
                CMove(
                    from_vessel=self.from_vessel,
                    to_vessel=self.separation_vessel,
                    volume="all",  # FIXME! Volume tracking
                    aspiration_speed=DEFAULT_CANULA_FILTER_ASPIRATION,
                )
            )
            steps.append(FlushTubing(to_vessel=self.separation_vessel))
        else:
            if self.from_vessel != self.separation_vessel:
                if self.from_vessel != self.last_cartridge:
                    # Transfer everything to collector
                    steps.append(
                        Filter(
                            vessel=self.from_vessel,
                            filtrate_vessel=self.last_cartridge,
                            clean="False",
                            removes=False,
                        )
                    )
                # Move from from_vessel to separation_vessel
                steps.append(
                    CMove(
                        from_vessel=self.last_cartridge,
                        from_port=self.from_port,
                        to_vessel=self.separation_vessel,
                        volume="all",  # FIXME! Volume tracking
                        aspiration_speed=DEFAULT_CANULA_FILTER_ASPIRATION,
                    )
                )
                steps.append(FlushTubing(to_vessel=self.separation_vessel))
        return steps

    def _get_add_solvent_step(self) -> list[Step]:
        """Add washing/extracting solvent to separator.

        Returns:
            List[Step]: Add Steps
        """

        steps = []

        # Solvent is defined, add an Add step
        if self.solvent:
            # Start stirring separation vessel
            steps.append(
                CSwitchStirrer(pneumatic_controller=self.pneumatic_controller, on=True)
            )
            # Move solvent to separation_vessel
            steps.append(
                Add(
                    reagent=self.solvent,
                    vessel=self.separation_vessel,
                    volume=self.solvent_volume,
                    waste_vessel=self.waste_vessel,
                    speed=DEFAULT_SOLVENT_SEPARATOR,
                )
            )

        return steps

    def _get_stir_separator_before_separation_steps(self) -> list[Step]:
        """Stir separator and wait for phases to appear.

        Returns:
            List[Step]: Stirring steps
        """
        if not self._cleaned:
            self._cleaned = True
            return [
                CleanVessel(
                    vessel=self.to_vessel,
                    solvent=self._cleaning_solvent,
                    stir_time=DEFAULT_STIR_TIME_CLEANING,
                    volume=DEFAULT_CLEANING_SEPARATION_VOLUME,
                    repeats=1,
                    dry=False,
                ),
                Wait(time=self.stir_time),
                # Stir separation_vessel
                CSwitchStirrer(
                    pneumatic_controller=self.pneumatic_controller, on=False
                ),
                # Wait for phases to separate
                Wait(time=self.settling_time),
            ]
        else:
            return [
                Wait(time=self.stir_time),
                # Stir separation_vessel
                CSwitchStirrer(
                    pneumatic_controller=self.pneumatic_controller, on=False
                ),
                # Wait for phases to separate
                Wait(time=self.settling_time),
            ]

    #######################
    # Non-Safe Separation #
    #######################

    def _get_final_separate_phases_step(self) -> list[Step]:
        """Get final SeparatePhases step in separation routine.

        Returns:
            List[Step]: SeparatePhase steps
        """

        waste_phase_to_vessel_to_use = self.waste_phase_to_vessel_to_use
        waste_phase_to_port = self.waste_phase_to_port
        if self._waste_phase_in_buffer:
            waste_phase_to_vessel_to_use = self._waste_phase_in_buffer
            waste_phase_to_port = None

        # Product is in the bottom phase of the separator
        if self.product_phase == "bottom":
            # Not moving back into separator
            if self.to_vessel != self.separation_vessel:
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.to_vessel,
                        lower_phase_port=self.to_port,
                        upper_phase_vessel=waste_phase_to_vessel_to_use,
                        upper_phase_port=waste_phase_to_port,
                        dead_volume_vessel=self.dead_volume_target,
                        dead_volume_through=self.through,
                        lower_phase_through=self.through,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                ]

            # Moving back into separator
            else:
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.waste_phase_to_vessel_to_use,
                        upper_phase_port=self.waste_phase_to_port,
                        dead_volume_vessel=self.dead_volume_target,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.separation_vessel,
                        volume="all",
                    ),
                ]

        # Product in the top phase of the separator
        else:
            # Require more than one separation and moving back into the
            # separator
            if (
                self.repeats > 1
                and self.to_vessel == self.separation_vessel
                and self.purpose == "extract"
            ):
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.waste_phase_to_vessel_to_use,
                        lower_phase_port=self.waste_phase_to_port,
                        upper_phase_vessel=self.to_vessel,
                        dead_volume_vessel=self.dead_volume_target,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[1],
                        to_vessel=self.separation_vessel,
                        volume="all",
                    ),
                ]

            # Waste phase going back into separator
            elif self.waste_phase_to_vessel_to_use == self.separation_vessel:
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.to_vessel,
                        upper_phase_port=self.to_port,
                        dead_volume_vessel=self.dead_volume_target,
                        upper_phase_through=self.through,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.waste_phase_to_vessel_to_use,
                        volume="all",
                    ),
                ]

            # Default separation
            return [
                SeparatePhases(
                    separation_vessel=self.separation_vessel,
                    lower_phase_vessel=self.waste_phase_to_vessel_to_use,
                    lower_phase_port=self.waste_phase_to_port,
                    upper_phase_vessel=self.to_vessel,
                    upper_phase_port=self.to_port,
                    dead_volume_vessel=self.dead_volume_target,
                    upper_phase_through=self.through,
                    failure_vessel=self.separation_vessel,
                    high_conductivity_phase=self.high_conductivity_phase,
                )
            ]

    def _get_multi_wash_loop_separate_phases(self) -> list[Step]:
        """Get CSeparatePhases in wash routine, if there is another
        separation to be performed after. Ensure product phase ends up
        in back in separator.

        Returns:
            List[Step]: Separate Phases steps
        """

        # List to hold the steps
        steps = []

        # Product is in the bottom phase of the separator
        if self.product_phase == "bottom":
            # Not moving back into the separator
            if self.to_vessel != self.separation_vessel:

                # Waste phase not going to separator
                if self.waste_phase_to_vessel != self.separation_vessel:
                    waste_phase_to_vessel_to_use = self.waste_phase_to_vessel_to_use
                    waste_phase_to_port = self.waste_phase_to_port

                # Waste phase going to separator, use buffer flask and transfer
                # at end
                else:
                    waste_phase_to_vessel_to_use = self.buffer_flasks[1]
                    self._waste_phase_in_buffer = self.buffer_flasks[1]
                    waste_phase_to_port = None

                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=waste_phase_to_vessel_to_use,
                            upper_phase_port=waste_phase_to_port,
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        # Move to_vessel to separation_vessel
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

            # Moving back into separator
            else:
                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=self.waste_phase_to_vessel_to_use,
                            upper_phase_port=self.waste_phase_to_port,
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

        # Product phase is in the top phase of the separator
        else:
            # Moving waste phase to different vessel
            if self.waste_phase_to_vessel_to_use != self.separation_vessel:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.waste_phase_to_vessel_to_use,
                        lower_phase_port=self.waste_phase_to_port,
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.waste_phase_to_vessel_to_use
                            if self.remove_dead_volume
                            else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )

            # Moving waste phase back into separation vessel
            else:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.buffer_flasks[0] if self.remove_dead_volume else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )

        # Separation Steps
        return steps

    def _get_multi_extract_loop_separate_phases(self) -> list[Step]:
        """Get SeparatePhases in extract routine, if there is another
        separation to be performed after. Ensure waste phase ends up in
        back in separator.

        Returns:
            List[Step]: SeparatePhases steps
        """

        # List to hold steps
        steps = []

        # Product is in the bottom phase of the separator
        if self.product_phase == "bottom":
            # Not moving back into the separator
            if self.to_vessel != self.separation_vessel:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.to_vessel,
                        lower_phase_port=self.to_port,
                        lower_phase_through=self.through,
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.to_vessel if self.remove_dead_volume else None
                        ),
                        dead_volume_through=self.through,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )

            # Moving back into the separtor
            else:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.buffer_flasks[0] if self.remove_dead_volume else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )

        # Product is in the top phase of the separator
        else:
            # Not moving back into the separator
            if self.to_vessel != self.separation_vessel:
                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=self.to_vessel,
                            upper_phase_port=self.to_port,
                            upper_phase_through=self.through,
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        # Move waste phase in buffer flask back to separation_vessel
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                            dispensing_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                        ),
                    ]
                )

            # Moving back into the sepatator
            else:
                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=self.buffer_flasks[1],
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

        # Separation steps
        return steps

    ###################
    # Safe Separation #
    ###################

    def _get_final_separate_phases_step_safe(self) -> list[Step]:
        """Get final SeparatePhases step in separation routine SAFE TBD.

        Returns:
            List[Step]: SeparatePhase steps
        """

        waste_phase_to_vessel_to_use = self.waste_phase_to_vessel_to_use
        waste_phase_to_port = self.waste_phase_to_port
        if self._waste_phase_in_buffer:
            waste_phase_to_vessel_to_use = self._waste_phase_in_buffer
            waste_phase_to_port = None

        # Product is in the bottom phase of the separator
        if self.product_phase == "bottom":
            # Not moving back into separator
            if self.to_vessel != self.separation_vessel:
                if self.pneumatic_controller_to_vessel is None:
                    return [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=waste_phase_to_vessel_to_use,
                            upper_phase_port=waste_phase_to_port,
                            dead_volume_vessel=self.dead_volume_target,
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        CleanBackbone(
                            solvent=self._cleaning_solvent,
                            n_cleans=DEFAULT_CLEAN_BACKBONE_SEPARATE,
                            volume=DEFAULT_CLEAN_BACKBONE_VOLUME,
                        ),
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.to_vessel,
                            dispense_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                            to_port=self.to_port,
                            volume="all",
                            through=self.through,
                        ),
                        FlushTubing(
                            to_vessel=self.to_vessel,
                            volume=DEFAULT_FLUSH_TUBE_SEPARATOR,
                            dispense_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                            through_cartridge=self.through,
                        ),
                    ]
                else:
                    return [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=waste_phase_to_vessel_to_use,
                            upper_phase_port=waste_phase_to_port,
                            dead_volume_vessel=self.dead_volume_target,
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        CleanBackbone(
                            solvent=self._cleaning_solvent,
                            n_cleans=DEFAULT_CLEAN_BACKBONE_SEPARATE,
                            volume=DEFAULT_CLEAN_BACKBONE_VOLUME,
                        ),
                        CSwitchVacuum(
                            pneumatic_controller=self.pneumatic_controller_to_vessel,
                            port=self.pneumatic_controller_to_vessel_port,
                        ),
                        Wait(time=DEFAULT_BEFORE_PURGE_TIME),
                        CSwitchPump(
                            pneumatic_controller=self.pneumatic_controller_to_vessel,
                            on=False,
                        ),
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.to_vessel,
                            dispense_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                            to_port=self.to_port,
                            volume="all",
                            through=self.through,
                        ),
                        FlushTubing(
                            to_vessel=self.to_vessel,
                            volume=DEFAULT_FLUSH_TUBE_SEPARATOR,
                            dispense_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                            through_cartridge=self.through,
                        ),
                    ]

            # Moving back into separator
            else:
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.waste_phase_to_vessel_to_use,
                        upper_phase_port=self.waste_phase_to_port,
                        dead_volume_vessel=self.dead_volume_target,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.separation_vessel,
                        volume="all",
                    ),
                ]

        # Product in the top phase of the separator
        else:
            # Require more than one separation and moving back into the
            # separator
            if (
                self.repeats > 1
                and self.to_vessel == self.separation_vessel
                and self.purpose == "extract"
            ):
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.to_vessel,
                        dead_volume_vessel=self.dead_volume_target,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[1],
                        to_vessel=self.separation_vessel,
                        volume="all",
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.waste_phase_to_vessel_to_use,
                        to_port=self.waste_phase_to_port,
                        volume="all",
                    ),
                ]

            # Waste phase going back into separator
            elif self.waste_phase_to_vessel_to_use == self.separation_vessel:
                return [
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.to_vessel,
                        upper_phase_port=self.to_port,
                        dead_volume_vessel=self.dead_volume_target,
                        upper_phase_through=self.through,
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    ),
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.waste_phase_to_vessel_to_use,
                        volume="all",
                    ),
                ]

            # Default separation
            return [
                SeparatePhases(
                    separation_vessel=self.separation_vessel,
                    lower_phase_vessel=self.buffer_flasks[0],
                    upper_phase_vessel=self.to_vessel,
                    upper_phase_port=self.to_port,
                    dead_volume_vessel=self.dead_volume_target,
                    upper_phase_through=self.through,
                    failure_vessel=self.separation_vessel,
                    high_conductivity_phase=self.high_conductivity_phase,
                ),
                CMove(
                    from_vessel=self.buffer_flasks[0],
                    to_vessel=self.waste_phase_to_vessel_to_use,
                    to_port=self.waste_phase_to_port,
                    volume="all",
                ),
            ]

    def _get_multi_wash_loop_separate_phases_safe(self) -> list[Step]:
        """Get CSeparatePhases in wash routine, if there is another
        separation to be performed after. Ensure product phase ends up
        in back in separator. SAFE TBD.

        Returns:
            List[Step]: Separate Phases steps
        """

        # List to hold the steps
        steps = []

        # Product is in the bottom phase of the separator
        if self.product_phase == "bottom":
            # Not moving back into the separator
            if self.to_vessel != self.separation_vessel:

                # Waste phase not going to separator
                if self.waste_phase_to_vessel != self.separation_vessel:
                    waste_phase_to_vessel_to_use = self.waste_phase_to_vessel_to_use
                    waste_phase_to_port = self.waste_phase_to_port

                # Waste phase going to separator, use buffer flask and transfer
                # at end
                else:
                    waste_phase_to_vessel_to_use = self.buffer_flasks[1]
                    self._waste_phase_in_buffer = self.buffer_flasks[1]
                    waste_phase_to_port = None

                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=waste_phase_to_vessel_to_use,
                            upper_phase_port=waste_phase_to_port,
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        # Move to_vessel to separation_vessel
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

            # Moving back into separator
            else:
                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=self.waste_phase_to_vessel_to_use,
                            upper_phase_port=self.waste_phase_to_port,
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

        # Product phase is in the top phase of the separator
        else:
            # Moving waste phase to different vessel
            if self.waste_phase_to_vessel_to_use != self.separation_vessel:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.buffer_flasks[0] if self.remove_dead_volume else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )
                steps.append(
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.waste_phase_to_vessel_to_use,
                        to_port=self.waste_phase_to_port,
                        volume="all",
                    )
                )
            # Moving waste phase back into separation vessel
            else:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.buffer_flasks[0] if self.remove_dead_volume else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )

        # Separation Steps
        return steps

    def _get_multi_extract_loop_separate_phases_safe(self) -> list[Step]:
        """Get SeparatePhases in extract routine, if there is another
        separation to be performed after. Ensure waste phase ends up in
        back in separator. SAFE TBD.

        Returns:
            List[Step]: SeparatePhases steps
        """

        # List to hold steps
        steps = []

        # Product is in the bottom phase of the separator
        if self.product_phase == "bottom":
            # Not moving back into the separator
            if self.to_vessel != self.separation_vessel:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.to_vessel if self.remove_dead_volume else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )
                steps.append(
                    CMove(
                        from_vessel=self.buffer_flasks[0],
                        to_vessel=self.to_vessel,
                        to_port=self.to_port,
                        volume="all",
                        through=self.through,
                        dispense_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                    )
                )
                steps.append(
                    FlushTubing(
                        to_vessel=self.to_vessel,
                        volume=DEFAULT_FLUSH_TUBE_SEPARATOR,
                        dispense_speed=DEFAULT_DISPENSE_THROUGH_SPEED,
                        through_cartridge=self.through,
                    )
                )

            # Moving back into the separtor
            else:
                steps.append(
                    SeparatePhases(
                        separation_vessel=self.separation_vessel,
                        lower_phase_vessel=self.buffer_flasks[0],
                        upper_phase_vessel=self.separation_vessel,
                        dead_volume_vessel=(
                            self.buffer_flasks[0] if self.remove_dead_volume else None
                        ),
                        failure_vessel=self.separation_vessel,
                        high_conductivity_phase=self.high_conductivity_phase,
                    )
                )

        # Product is in the top phase of the separator
        else:
            # Not moving back into the separator
            if self.to_vessel != self.separation_vessel:
                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=self.to_vessel,
                            upper_phase_port=self.to_port,
                            upper_phase_through=self.through,
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        # Move waste phase in buffer flask back to separation_vessel
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

            # Moving back into the sepatator
            else:
                steps.extend(
                    [
                        SeparatePhases(
                            separation_vessel=self.separation_vessel,
                            lower_phase_vessel=self.buffer_flasks[0],
                            upper_phase_vessel=self.buffer_flasks[1],
                            dead_volume_vessel=(
                                self.buffer_flasks[0]
                                if self.remove_dead_volume
                                else None
                            ),
                            failure_vessel=self.separation_vessel,
                            high_conductivity_phase=self.high_conductivity_phase,
                        ),
                        CMove(
                            from_vessel=self.buffer_flasks[0],
                            to_vessel=self.separation_vessel,
                            volume="all",
                        ),
                    ]
                )

        # Separation steps
        return steps

    ################################
    # Complete Separation Routines #
    ################################

    def _get_single_separation_steps(self) -> list[Step]:
        """Get full separation routine for 1 wash/extraction.

        Returns:
            List[Step]: Single separation routine
        """

        # If necessary, Transfer from_vessel to separation_vessel
        steps = self._get_initial_reaction_mixture_transfer_step()

        # Rinse cartrdiges
        steps.extend(self._get_rinse_steps())

        steps.extend(self._get_add_solvent_step())

        # Stir separator
        steps.extend(self._get_stir_separator_before_separation_steps())

        # Separate, vessels depending on self.product_phase
        if self.safe_mode:
            steps.extend(self._get_final_separate_phases_step_safe())
        else:
            steps.extend(self._get_final_separate_phases_step())
        return steps

    def _get_multi_wash_steps(self) -> list[Step]:
        """Get full separation routine for >1 washes.

        Returns:
            List[Step]: Separation routine for > 1 wash
        """

        # If necessary, Transfer from_vessel to separation_vessel
        steps = self._get_initial_reaction_mixture_transfer_step()

        # Rinse cartrdiges
        steps.extend(self._get_rinse_steps())

        # Add solvent
        steps.extend(self._get_add_solvent_step())

        # Stir separator
        steps.extend(self._get_stir_separator_before_separation_steps())

        for _ in range(self.repeats - 1):
            # Separate phases, and make sure product phase ends up back in
            # separator
            if self.safe_mode:
                steps.extend(self._get_multi_wash_loop_separate_phases_safe())
            else:
                steps.extend(self._get_multi_wash_loop_separate_phases())

            # Add more solvent
            steps.extend(self._get_add_solvent_step())

            # Stir
            steps.extend(self._get_stir_separator_before_separation_steps())

        # Add final steps
        if self.safe_mode:
            steps.extend(self._get_final_separate_phases_step_safe())
        else:
            steps.extend(self._get_final_separate_phases_step())

        # Waste phase was sent to buffer, now send to waste_phase_to_vessel
        if self._waste_phase_in_buffer:
            steps.append(
                CMove(
                    from_vessel=self._waste_phase_in_buffer,
                    to_vessel=self.waste_phase_to_vessel_to_use,
                    volume="all",
                )
            )

        return steps

    def _get_multi_extract_steps(self) -> list[Step]:
        """Get full separation routine for >1 extractions.

        Returns:
            List[Step]: Separation routine for > 1 extraction.
        """

        # If necessary, Transfer from_vessel to separation_vessel
        steps = self._get_initial_reaction_mixture_transfer_step()

        # Rinse cartrdiges
        steps.extend(self._get_rinse_steps())

        # Add solvent
        steps.extend(self._get_add_solvent_step())

        # Stir separator
        steps.extend(self._get_stir_separator_before_separation_steps())

        for _ in range(self.repeats - 1):
            # Separate phases, and make sure waste phase ends up back in
            # separator
            if self.safe_mode:
                steps.extend(self._get_multi_extract_loop_separate_phases_safe())
            else:
                steps.extend(self._get_multi_extract_loop_separate_phases())

            # Add more solvent
            steps.extend(self._get_add_solvent_step())

            # Stir
            steps.extend(self._get_stir_separator_before_separation_steps())

        # Add final steps
        if self.safe_mode:
            steps.extend(self._get_final_separate_phases_step_safe())
        else:
            steps.extend(self._get_final_separate_phases_step())

        return steps

    ####################################
    #  Abstract Method implementations #
    ####################################

    def sanity_checks(self, graph: MultiDiGraph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=(len(self.buffer_flasks) >= self.buffer_flasks_required),
                error_msg="Not enough buffer flasks in graph. Create buffer\
                    flasks as ChemputerFlask nodes with an empty chemical property.",
            ),
            SanityCheck(
                condition=self.to_vessel != self.waste_phase_to_vessel_to_use,
                error_msg="Separate step `to_vessel` must be different to\
                    `waste_phase_to_vessel` otherwise both phases end up in\
                    the same vessel.",
            ),
            SanityCheck(
                condition=not self.solvent or self.solvent_volume > 0,
                error_msg="Solvent volume must be greater than 0 mL if solvent\
                    specified.",
            ),
            SanityCheck(
                condition=self.purpose in ["extract", "wash"],
                error_msg=f'"{self.purpose}" is invalid for Separate `purpose`\
                    property. Valid values: "extract" or "wash".',
            ),
            SanityCheck(
                condition=self.repeats > 0,
                error_msg=f"Separate `repeats` property must be > 1.\
                    {self.repeats} is an invalid value.",
            ),
            SanityCheck(
                condition=self.solvent is not None or self.repeats == 1,
                error_msg="Multiple separations without adding any solvent\
                    makes no sense.",
            ),
        ]

    @property
    def buffer_flasks_required(self) -> int:
        """This was done pretty rigorously by going through get_steps
        and seeing what happens in every situation. Please update this
        if Separate get_steps is updated.

        Returns:
            int: Total number of buffer flasks required
        """

        n_buffer_flasks_required = 0

        # More than one separation
        if self.repeats > 1:
            # Performing a Wash
            if self.purpose == "wash":
                # Require 1 flask if product in bottom phase
                if self.product_phase == "bottom":
                    # Waste phase not going to separator
                    if self.waste_phase_to_vessel != self.separation_vessel:
                        n_buffer_flasks_required = 1

                    # Waste phase going to separator
                    else:
                        n_buffer_flasks_required = 2

                # Moving waste phase back to separator requires 1 flask
                else:
                    if self.waste_phase_to_vessel == self.separation_vessel:
                        n_buffer_flasks_required = 1

            # Performing an Extraction
            elif self.purpose == "extract":
                # Product is in bottom phase
                if self.product_phase == "bottom":
                    # Moving back into separator requires 1 flask
                    if self.to_vessel == self.separation_vessel:
                        n_buffer_flasks_required = 1

                # Product is in the top phase of the separtator
                else:
                    # Moving back into separator requires 2 flasks in this case
                    if self.to_vessel == self.separation_vessel:
                        n_buffer_flasks_required = 2

                    # Not moving back, just require 1 flask
                    else:
                        n_buffer_flasks_required = 1

        # Performing single separation
        else:
            # Product is in the bottom phase of the separator
            if self.product_phase == "bottom":
                # Moving back into the separator requires 1 flask
                if self.to_vessel == self.separation_vessel:
                    n_buffer_flasks_required = 1

            # Product is in the top phase of the separator
            else:
                # Waste phase getting moved back into separation vessel
                if self.waste_phase_to_vessel == self.separation_vessel:
                    # Require 1 flask for this
                    n_buffer_flasks_required = 1

        # In safe-mode: require at least 1 buffer flask
        if self.safe_mode:
            n_buffer_flasks_required = max(1, n_buffer_flasks_required)

        # Total number of buffer flasks required
        return n_buffer_flasks_required

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get the requirements needed for this step.

        Returns:
            Dict[str, Dict[str, Any]]: Step requirements
        """

        return {
            "separation_vessel": {
                "separator": True,
            }
        }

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
