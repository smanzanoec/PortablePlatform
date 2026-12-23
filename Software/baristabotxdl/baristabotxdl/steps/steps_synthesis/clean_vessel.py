"""
.. module:: steps_synthesis.clean_vessel
    :platforms: Unix, Windows
    :synopsis: XDL Step for cleaning a vessel

"""

# External
from typing import Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import REAGENT_PROP_TYPE, VESSEL_PROP_TYPE
from xdl.context import Context
from xdl.steps import Step
from xdl.steps.templates import AbstractCleanVesselStep
from xdl.utils.misc import SanityCheck
from xdl.utils.prop_limits import (
    ROTATION_SPEED_PROP_LIMIT,
    TEMP_PROP_LIMIT,
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT,
)

# Relative
from baristabotxdl.constants import CHEMPUTER_WASTE, REACTOR_CLASSES
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CMove, CSwitchStirrer
from baristabotxdl.steps.steps_synthesis import Dry, Filter
from baristabotxdl.steps.steps_utility import Stir, Wait
from baristabotxdl.utils.execution import (
    get_nearest_node,
    get_pneumatic_controller,
    get_vessel_type,
)
from baristabotxdl.utils.prop_limits import VESSEL_TYPE_PROP_LIMIT


class CleanVessel(ChemputerStep, AbstractCleanVesselStep):
    """Clean given vessel with given solvent.

    Args:
        vessel (str): Vessel to clean.
        solvent (str): Solvent to clean vessel with.
        stir_time (float): Time to stir for after solvent is added.
        stir_speed (float): Speed to stir at in RPM.
        volume (float): Volume of solvent to use. If not supplied will be
            given internally according to vessel max volume.
        repeats (int): Number of repeats to do.
        waste_vessel (str): Given internally. Vessel to send waste solvent
            to.
        vacuum (str): Internal property. Used to tell if drying is possible.
    """

    DEFAULT_PROPS = {
        "temp": None,
        "volume": None,
        "stir_time": "1 minute",
        "repeats": 2,
        "dry": True,
        "dry_time": "10 mins",
        "dry_temp": "25",
    }

    PROP_TYPES = {
        "vessel": VESSEL_PROP_TYPE,
        "solvent": REAGENT_PROP_TYPE,
        "stir_time": float,
        "stir_speed": float,
        "temp": float,
        "dry": bool,
        "dry_time": float,
        "dry_temp": float,
        "volume": float,
        "repeats": int,
        "waste_vessel": str,
        "vessel_type": str,
        "heater": str,
        "pneumatic_controller": str,
    }

    INTERNAL_PROPS = [
        "waste_vessel",
        "vessel_type",
        "heater",
        "stir_speed",
        "pneumatic_controller",
    ]

    PROP_LIMITS = {
        "stir_time": TIME_PROP_LIMIT,
        "dry_time": TIME_PROP_LIMIT,
        "stir_speed": ROTATION_SPEED_PROP_LIMIT,
        "temp": TEMP_PROP_LIMIT,
        "dry_temp": TEMP_PROP_LIMIT,
        "volume": VOLUME_PROP_LIMIT,
        "vessel_type": VESSEL_TYPE_PROP_LIMIT,
    }

    DO_NOT_SCALE = True

    #: Fraction of vessel max volume to use as solvent volume in CleanVessel
    # step.
    CLEAN_VESSEL_VOLUME_FRACTION: float = 0.2

    #: Volume in mL of liquid to transfer to waste before start of cleaning to
    # ensure that all residual liquid is gone, and also at end to ensure that
    # all solvent is gone.
    EXCESS_WITHDRAWAL_VOLUME: float = 7.5

    #: Time to dry for in seconds if user doesn't supply `dry_time` prop. Reason
    #: this doesn't use normal default prop system is that the default should be
    #: `None`, so that it's known if user passed a value or not.
    FALLBACK_DRY_TIME: float = 3600

    #: Temp to dry at if user doesn't supply `dry_temp` prop. Reason
    #: this doesn't use normal default prop system is that the default should be
    #: `None`, so that it's known if user passed a value or not.
    FALLBACK_DRY_TEMP: float = 25

    #: Speed to stir at with hotplate in RPM
    HOTPLATE_STIR_SPEED: int = 400

    #: Speed to stir at with stirrer in RPM
    STIRRER_STIR_SPEED: int = 500

    def __init__(
        self,
        vessel: str,
        solvent: str,
        stir_time: Optional[float] = "default",
        temp: Optional[float] = "default",
        dry: Optional[bool] = "default",
        dry_time: Optional[float] = "default",
        dry_temp: Optional[float] = "default",
        volume: Optional[float] = "default",
        repeats: Optional[int] = "default",
        # Internal properties
        waste_vessel: Optional[str] = None,
        vessel_type: Optional[str] = None,
        heater: Optional[str] = None,
        chiller: Optional[str] = None,
        stir_speed: Optional[float] = None,
        pneumatic_controller: Optional[str] = None,
        **kwargs,
    ) -> None:

        self._vessel_class = None

        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/repeats up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """

        # Obtain volume is not defined
        if self.volume is None:
            self.volume = (
                graph.nodes[self.vessel]["max_volume"]
                * self.CLEAN_VESSEL_VOLUME_FRACTION
            )

        # Obtain vessel type if not defined
        if not self.vessel_type:
            self.vessel_type = get_vessel_type(graph, self.vessel)
            self._vessel_class = graph.nodes[self.vessel]["class"]
        # Obtain waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(graph, self.vessel, CHEMPUTER_WASTE)

        # Get pneumatic controller to stop sensors
        if not self.pneumatic_controller:
            self.pneumatic_controller, _ = get_pneumatic_controller(graph)

        # Update context of steps
        self._force_relink_contexts()

    def sanity_checks(self, graph: MultiDiGraph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """
        return [
            SanityCheck(
                condition=self.solvent,
                error_msg=f"No solvent vessel found in graph for {self.solvent}",
            ),
            SanityCheck(
                condition=self.waste_vessel,
                error_msg=f'No waste vessel found for "{self.vessel}".',
            ),
            SanityCheck(
                condition=self.repeats > 0,
                error_msg=f"`repeats` property must be > 0. {self.repeats} is an\
 invalid value.",
            ),
            SanityCheck(
                condition=self.volume and self.volume > 0,
                error_msg=f"`volume` must be > 0. {self.volume} is an invalid\
 value.",
            ),
        ]

    def get_steps(self) -> list[Step]:
        """Get the list of steps to execute.

        Returns:
            List[Step]: Steps to execute
        """
        steps = []

        for _ in range(self.repeats):
            if self.vessel_type == "separator":
                steps += self.get_separator_steps()

            if self.vessel_type in [
                "reactionware filter",
                "reactionware reactor",
            ]:
                steps += self.get_reactionware_steps()

        return steps

    def get_separator_steps(self) -> list[Optional[Step]]:
        """Get steps associated with cleaning the separator vessel.

        Returns:
            List[Optional[Step]]: Steps for CleanVessel separator
        """
        volume_to_withdraw = self.volume + CleanVessel.EXCESS_WITHDRAWAL_VOLUME

        steps = [
            CSwitchStirrer(pneumatic_controller=self.pneumatic_controller, on=True),
            CMove(
                from_vessel=self.solvent,
                to_vessel=self.vessel,
                volume=self.volume,
            ),
            # Add(reagent=self.solvent, vessel=self.vessel, volume=self.volume),
            Wait(time=self.stir_time),
            CSwitchStirrer(pneumatic_controller=self.pneumatic_controller, on=False),
            CMove(
                from_vessel=self.vessel,
                to_vessel=self.waste_vessel,
                volume=volume_to_withdraw,
            ),
        ]

        return steps

    def get_reactionware_steps(self) -> list[Optional[Step]]:
        """Get steps associated with cleaning the cartrdiges.

        Returns:
            List[Optional[Step]]: Steps for CleanVessel Reactionware
        """

        if self._vessel_class in REACTOR_CLASSES:
            return [
                CMove(
                    from_vessel=self.solvent,
                    to_vessel=self.vessel,
                    volume=self.volume,
                ),
                Stir(vessel=self.vessel, time=self.stir_time),
                CMove(
                    from_vessel=self.vessel,
                    to_vessel=self.waste_vessel,
                    volume="all",
                ),
            ]  # FIXME Track volume
        if self.dry:
            return [
                CMove(
                    from_vessel=self.solvent,
                    to_vessel=self.vessel,
                    volume=self.volume,
                ),
                Stir(vessel=self.vessel, time=self.stir_time),
                Filter(vessel=self.vessel, clean="False"),
                Dry(vessel=self.vessel, time=self.dry_time, temp=self.dry_temp),
            ]
        else:
            return [
                CMove(
                    from_vessel=self.solvent,
                    to_vessel=self.vessel,
                    volume=self.volume,
                ),
                Stir(vessel=self.vessel, time=self.stir_time),
                Filter(vessel=self.vessel, clean="False"),
            ]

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
