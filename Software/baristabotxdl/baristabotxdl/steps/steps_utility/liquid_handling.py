# External
from typing import Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import VESSEL_PROP_TYPE
from xdl.steps.base_steps import AbstractStep, Step
from xdl.utils.prop_limits import VOLUME_PROP_LIMIT

# Relative
from baristabotxdl.constants import (
    DEFAULT_AIR_FLUSH_TUBE_VOLUME,
    DEFAULT_ASPIRATION_SPEED,
    DEFAULT_DISPENSE_SPEED,
    DEFAULT_MOVE_SPEED,
    DEFAULT_SPEED_AIR_FLUSH,
    DEFAULT_SPEED_AIR_MOVE,
    PORT_PROP_TYPE,
)
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CMove
from baristabotxdl.utils.execution import (
    get_flush_tube_vessel,
    get_pneumatic_controller,
    get_reagent_vessel,
    get_waste_vessel,
)


class PrimePumpForAdd(ChemputerStep, AbstractStep):
    """Prime pump attached to given reagent flask in anticipation of Add
    step.

    Args:
        reagent (str): Reagent to prime pump for addition.
        volume (float): Volume to prime
        reagent_vessel (str): Reagent vessel to use
        waste_vessel (str): Waste vessel to use
    """

    DEFAULT_PROPS = {
        "volume": "3 mL",
        "move_speed": DEFAULT_MOVE_SPEED,  # mL / min
        "aspiration_speed": DEFAULT_ASPIRATION_SPEED,  # mL / min
        "dispense_speed": DEFAULT_DISPENSE_SPEED,  # mL / min
        "through_cartridge": None,
    }

    INTERNAL_PROPS = [
        "reagent_vessel",
        "waste_vessel",
    ]

    PROP_TYPES = {
        "reagent": str,
        "volume": float,
        "reagent_vessel": str,
        "waste_vessel": str,
        "move_speed": float,
        "aspiration_speed": float,
        "dispense_speed": float,
        "through_cartridge": str,
    }

    PROP_LIMITS = {
        "volume": VOLUME_PROP_LIMIT,
    }

    def __init__(
        self,
        reagent: str,
        volume: Optional[float] = "default",
        move_speed: Optional[float] = "default",
        aspiration_speed: Optional[float] = "default",
        dispense_speed: Optional[float] = "default",
        through_cartridge: Optional[str] = "default",
        # Internal properties
        reagent_vessel: Optional[str] = None,
        waste_vessel: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        # Obtain the reagent vessel if not defined
        if not self.reagent_vessel:
            self.reagent_vessel = get_reagent_vessel(graph, self.reagent)
        if not self.waste_vessel:
            self.waste_vessel = get_waste_vessel(graph, self.reagent_vessel)

    def get_steps(self) -> list[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        return [
            CMove(
                from_vessel=self.reagent_vessel,
                to_vessel=self.waste_vessel,
                volume=self.volume,
                move_speed=self.move_speed,
                aspiration_speed=self.aspiration_speed,
                dispense_speed=self.dispense_speed,
                through=self.through_cartridge,
            )
        ]


class FlushTubing(ChemputerStep, AbstractStep):
    """Flush tubing with inert gas (if present), otherwise air (if
    present), otherwise do nothing.

    Args:
        to_vessel (str): Vessel to move to
        to_port (str, optional): Port to move to. Defaults to None.
        volume (float, optional): Volume to flush. Defaults to 'default'.
        dispense_speed (float, optional): Pump speed. Defaults to 'default'.
        through_cartridge (str, optional): Cartridge to move through.
                                            Defaults to 'None'.
        flush_tube_vessel (str, optional): Vessel to move flushed solvent to.
                                            Defaults to 'None'.
    """

    PROP_TYPES = {
        "to_vessel": VESSEL_PROP_TYPE,
        "to_port": PORT_PROP_TYPE,
        "volume": float,
        "dispense_speed": float,
        "through_cartridge": str,
        "flush_tube_vessel": str,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
    }

    DEFAULT_PROPS = {
        "dispense_speed": DEFAULT_DISPENSE_SPEED,
        "volume": f"{DEFAULT_AIR_FLUSH_TUBE_VOLUME} mL",
        "to_port": None,
        "through_cartridge": None,
    }

    INTERNAL_PROPS = [
        "flush_tube_vessel",
        "pneumatic_controller",
        "pneumatic_controller_port",
    ]

    PROP_LIMITS = {
        "volume": VOLUME_PROP_LIMIT,
    }

    def __init__(
        self,
        to_vessel: str,
        to_port: Optional[str] = "default",
        volume: Optional[float] = "default",
        dispense_speed: Optional[float] = "default",
        through_cartridge: Optional[str] = "default",
        # Internal props
        flush_tube_vessel: Optional[str] = None,
        pneumatic_controller: Optional[str] = None,
        pneumatic_controller_port: Optional[str] = None,
        **kwargs,
    ):
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for exection.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.to_vessel)

        # Obtain the flush tube vessel if not defined
        if not self.flush_tube_vessel:
            self.flush_tube_vessel = get_flush_tube_vessel(
                graph, self.through_cartridge
            )

    def get_steps(self) -> Optional[list[Step]]:
        """Get the list of steps/base steps to execute.

        Returns:
            Optional[List[Step]]: Steps to execute. None if no flush vessel.
        """

        # Using a flush tube vessel, get movement step
        if self.flush_tube_vessel:
            return [
                CMove(
                    from_vessel=self.flush_tube_vessel,
                    to_vessel=self.to_vessel,
                    to_port=self.to_port,
                    through=self.through_cartridge,
                    move_speed=DEFAULT_SPEED_AIR_MOVE,
                    aspiration_speed=DEFAULT_SPEED_AIR_FLUSH,
                    dispense_speed=self.dispense_speed,
                    volume=DEFAULT_AIR_FLUSH_TUBE_VOLUME,
                )
            ]
        # No flush vessel, empty
        return []
