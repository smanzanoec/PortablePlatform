"""
.. module:: steps_utility.cleaning
    :platforms: Unix, Windows
    :synopsis: XDL steps related to cleaning the Chemputer backbone

"""

from typing import Optional

from networkx import MultiDiGraph

# XDL
from xdl.constants import REAGENT_PROP_TYPE
from xdl.errors import XDLError
from xdl.steps import AbstractStep, Step
from xdl.steps.templates import AbstractResetHandlingStep
from xdl.utils.misc import SanityCheck
from xdl.utils.prop_limits import VOLUME_PROP_LIMIT

from baristabotxdl.utils.execution import (
    get_backbone,
    get_reagent_vessel,
    get_waste_on_valve,
)
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CMove


class ResetHandling(ChemputerStep, AbstractResetHandlingStep):
    """This step directly wraps `CleanBackbone`. `CleanBackbone` is kept
    just for backwards compatibility with XDL procedures that use
    `CleanBackbone` explicitly.

    Clean backbone by pushing solvent to end valves on backbone. The choice
    of 3 cleans was chosen as this was shown to be more effective and faster
    than the previous backbone cleaning process of moving solvent to all waste
    vessels (using UV absorbance measurements of a dye).

    NOTE: The words 'near' and 'far' are used in this step just to describe
          the two distinct ends of the backbone. The 'near' end is not
          necessarily 'nearer' to the solvent valve. 'near' should be the
          leftmost valve on the graph and 'far' the rightmost.

    Arguments:
        solvent (str): Solvent to clean with.
        n_cleans (int): Number of times to push solvent to each end of the
            backbone.
        volume (float): Volume of solvent to push to each end of the backbone,
            each time.
        near_waste (str): Waste on one end of the backbone.
        far_waste (str): Waste on other end of the backbone.
        solvent_waste (str): Waste on valve connected to solvent vessel.
        solvent_vessel (str): Vessel containing solvent.
    """

    PROP_TYPES = {
        "solvent": REAGENT_PROP_TYPE,
        "repeats": int,
        "volume": float,
    }

    DEFAULT_PROPS = {
        "solvent": None,
        "repeats": 3,
        "volume": "3 mL",
    }

    PROP_LIMITS = {
        "volume": VOLUME_PROP_LIMIT,
    }

    def __init__(
        self,
        solvent: Optional[str] = "default",
        repeats: Optional[int] = "default",
        volume: Optional[float] = "default",
        **kwargs,
    ):
        super().__init__(locals())

    def get_steps(self):
        return [
            CleanBackbone(
                solvent=self.solvent,
                n_cleans=self.repeats,
                volume=self.volume,
            )
        ]


class CleanBackbone(ChemputerStep, AbstractStep):
    """Clean backbone by pushing solvent to end valves on backbone. The
    choice of 3 cleans was chosen as this was shown to be more effective
    and faster than the previous backbone cleaning process of moving
    solvent to all waste vessels (using UV absorbance measurements of a
    dye).

    NOTE: The words 'near' and 'far' are used in this step just to describe
          the two distinct ends of the backbone. The 'near' end is not
          necessarily 'nearer' to the solvent valve. 'near' should be the
          leftmost valve on the graph and 'far' the rightmost.

    Arguments:
        solvent (str): Solvent to clean with.
        n_cleans (int): Number of times to push solvent to each end of the
            backbone.
        volume (float): Volume of solvent to push to each end of the backbone,
            each time.
        near_waste (str): Waste on one end of the backbone.
        far_waste (str): Waste on other end of the backbone.
        solvent_waste (str): Waste on valve connected to solvent vessel.
        solvent_vessel (str): Vessel containing solvent.
    """

    PROP_TYPES = {
        "solvent": REAGENT_PROP_TYPE,
        "near_waste": str,
        "far_waste": str,
        "solvent_waste": str,
        "solvent_vessel": str,
        "solvent_valve": str,
        "n_cleans": int,
        "volume": float,
    }

    DEFAULT_PROPS = {
        "n_cleans": 3,
        "volume": "3 mL",
    }

    INTERNAL_PROPS = [
        "solvent_waste",
        "solvent_vessel",
        "solvent_valve",
    ]

    PROP_LIMITS = {
        "volume": VOLUME_PROP_LIMIT,
    }

    def __init__(
        self,
        solvent: str,
        n_cleans: Optional[int] = "default",
        volume: Optional[float] = "default",
        # Internal properties
        near_waste: Optional[str] = None,
        far_waste: Optional[str] = None,
        solvent_waste: Optional[str] = None,
        solvent_valve: Optional[str] = None,
        solvent_vessel: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution. Gets/sets/cleans up
        appropriate items in preparation for exection.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check

        Raises:
            XDLError: Cannot find the near or far end of the backbone
        """

        # Get solvent flask and waste
        self.solvent_vessel = get_reagent_vessel(graph, self.solvent)
        self.solvent_waste = get_waste_on_valve(graph, self.solvent_vessel)

        # Get the backbone
        backbone = get_backbone(graph, ordered=True)

        if not self.near_waste and not self.far_waste:
            # Get wastes on end of backbone
            if len(backbone) == 1:
                self.near_waste = get_waste_on_valve(graph, backbone[0])
                self.far_waste = self.near_waste
            elif len(backbone) > 1:
                self.near_waste = get_waste_on_valve(graph, backbone[0])
                self.far_waste = get_waste_on_valve(graph, backbone[-1])

            # Cannot find the backbone
            else:
                raise XDLError(f"Can't find backbone.\n{backbone}")

            # Cannot find the ends of the backbone
            if not self.near_waste:
                raise XDLError("Cannot find waste on left end of backbone.")
            if not self.far_waste:
                raise XDLError("Cannot find waste on right end of backbone.")

    def sanity_checks(self, graph) -> list[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step.

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        sanity_checks = [
            SanityCheck(
                condition=self.solvent_vessel,
                error_msg=f'Cannot find vessel containing "{self.solvent}"',
            ),
            SanityCheck(
                condition=self.volume > 0,
                error_msg=f"Volume ({self.volume} mL) must be > 0.",
            ),
            SanityCheck(
                condition=self.n_cleans,
                error_msg=f"Number of cleans ({self.n_cleans}) must be > 0.",
            ),
            SanityCheck(
                condition=self.far_waste,
                error_msg="Cannot find waste on right end of backbone.",
            ),
            SanityCheck(
                condition=self.near_waste,
                error_msg="Cannot find waste on left end of backbone.",
            ),
        ]

        return sanity_checks

    def get_steps(self) -> Optional[list[Step]]:
        """Get the list of steps/base steps to execute.

        Returns:
            Optional[List[Step]]: Steps to execute, none if no steps found
        """

        # No waste attached to solvent valve so use near and far waste if
        # available.
        if not self.solvent_waste:
            if self.near_waste:
                if self.far_waste:
                    if self.near_waste != self.far_waste:
                        return self.get_near_and_far_clean_steps()

                    else:
                        return self.get_near_clean_steps()

                else:
                    self.get_near_clean_steps()

            elif self.far_waste:
                return self.get_far_clean_steps()

        # Waste attached to solvent valve so don't push to this waste if it is
        # also the near or far waste.
        else:
            if self.solvent_waste != self.far_waste:
                if self.solvent_waste != self.near_waste:

                    if self.near_waste != self.far_waste:
                        # Solvent waste is not near or far waste
                        return self.get_near_and_far_clean_steps()

                    else:
                        return self.get_near_clean_steps()

                else:

                    # Solvent waste is near waste
                    return self.get_far_clean_steps()

            else:
                if self.solvent_waste != self.near_waste:

                    # Solvent waste is far waste
                    return self.get_near_clean_steps()
                else:

                    # Solvent waste is both near and far waste.
                    return self.get_near_clean_steps()

        return []

    def get_near_and_far_clean_steps(self) -> list[Step]:
        """Move to both ends of backbone.

        Returns:
            List[Step]: Movement steps to both ends of the backbone
        """

        return self.get_far_clean_steps() + self.get_near_clean_steps()

    def get_near_clean_steps(self) -> list[Step]:
        """Move to near end of the backbone.

        Returns:
            List[Step]: Movement steps to the near end of the backbone
        """

        return [
            CMove(
                from_vessel=self.solvent_vessel,
                to_vessel=self.near_waste,
                volume=self.volume,
                repeats=self.n_cleans,
            )
        ]

    def get_far_clean_steps(self) -> list[Step]:
        """Move to far end of the backbone.

        Returns:
            List[Step]: Movement steps to the far end of the backbone
        """

        return [
            CMove(
                from_vessel=self.solvent_vessel,
                to_vessel=self.far_waste,
                volume=self.volume,
                repeats=self.n_cleans,
            )
        ]
