from typing import Optional, Dict, Any, List
from xdl.steps.base_steps import Step, AbstractStep
from ..base_step import ChemputerStep
from .add import Add
from ..steps_utility import Transfer, Wait, Stir
from networkx import MultiDiGraph

from xdl.utils.misc import SanityCheck
from ...localisation import HUMAN_READABLE_STEPS
from ...constants import CHEMPUTER_WASTE
from ...utils.execution import (get_nearest_node)
from xdl.utils.prop_limits import (
    TIME_PROP_LIMIT,
    VOLUME_PROP_LIMIT
)

class SeparateReactionware(ChemputerStep, AbstractStep):
    """Extract contents of from_vessel using given amount of given solvent.
    It uses a floating_filter a separation_vessel, and a next reactor as a
    to_vessel.
    
    Args:
        purpose (str): 'extract' or 'wash'. Used in iter_vessel_contents.
        from_vessel (str): Cartridge name with contents to be separated.
        separation_vessel (str): Floating-Filter Cartridge name.
        to_vessel (str): Cartridge to send product phase to.
        solvent (str): Solvent to extract with.
        solvent_volume (float): Volume of solvent to extract with.
        product_phase (str): True if product in bottom phase, otherwise False.
        repeats (int): Number of separations to perform.
    """

    DEFAULT_PROPS = {
        'solvent_volume': '30 mL',
        'settling_time': '5 min',
    }

    PROP_TYPES = {
        'purpose': str,
        'from_vessel': str,
        'separation_vessel': str,
        'to_vessel': str,
        'product_phase': str,
        'solvent': str,
        'solvent_volume': float,
        'repeats': int,
        'settling_time': float
    }

    INTERNAL_PROPS = [
    ]

    PROP_LIMITS = {
        'solvent_volume': VOLUME_PROP_LIMIT,
        'settling_time': TIME_PROP_LIMIT,
    }

    def __init__(
        self,
        from_vessel: str,
        separation_vessel: str,
        to_vessel: str,
        product_phase: str,
        purpose: Optional[str] = "extract",
        solvent: Optional[str] = None,
        solvent_volume: Optional[float] = 'default',
        repeats: Optional[int] = 1,
        settling_time: Optional[float] = 'default',

        # Internal properties
        **kwargs
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepares the current step for execution.
        Gets/sets/cleans up appropriate items in preparation for execution.

        Args:
            graph (MultiDiGraph): Chemputer Graph to check
        """
        """Get the information for the manifold ports
        """


    def get_steps(self) -> List[Step]:
        """Get the list of steps/base steps to execute.

        Returns:
            List[Step]: Steps to execute.
        """
        if not self.repeats:
            self.repeats = 1

        if self.repeats > 1:
            if self.purpose:
                return self._get_multi_extract_steps()
        else:
            return self._get_single_separation_steps()

    def _get_initial_reaction_mixture_transfer_step(self):
        """Transfer reaction mixture to separator."""
        steps = []
        if self.from_vessel != self.separation_vessel:
            steps.append(
                # Move from from_vessel to separation_vessel
                Transfer(
                    from_vessel=self.from_vessel,
                    to_vessel=self.separation_vessel,
                    time='10 seconds'
                )
            )
        return steps

    def _get_add_solvent_step(self):
        steps = []
        if self.solvent:
            steps.append(
                # Move solvent to separation_vessel
                Add(reagent=self.solvent,
                    vessel=self.from_vessel,
                    volume=self.solvent_volume,
                )
            )
        return steps

    def _get_stir_separator_before_separation_steps(self):
        """Stir separator and wait for phases to appear."""
        return [
            # Stir separation_vessel
            Stir(vessel=self.separation_vessel,
                 time=self.settling_time,
                 stir_speed=400),
            # Wait for phases to separate
            Wait(time=30)
        ]

    def _get_final_separate_phases_step(self):
        """Get final SeparatePhases step in separation routine."""
        steps = []
        steps.append(
        Transfer(
            from_vessel=self.separation_vessel,
            to_vessel=self.to_vessel,
            time='10 seconds'
        )
        )
        return steps

    def _get_multi_extract_loop_separate_phases(self):
        """Get SeparatePhases in extract routine, if there is another separation
        to be performed after. Ensure waste phase ends up in back in separator.
        """
        steps = []
        steps.append(
        Transfer(
            from_vessel=self.from_vessel,
            to_vessel=self.separation_vessel,
            time='10 seconds'
        ),
        )
        return steps

    ################################
    # Complete Separation Routines #
    ################################

    def _get_single_separation_steps(self):
        """Get full separation routine for 1 wash/extraction."""
        #Transfer dissolved product from_vessel to separation_vessel
        steps = self._get_initial_reaction_mixture_transfer_step()

        steps.extend(self._get_add_solvent_step())

        # Stir separator
        steps.extend(self._get_stir_separator_before_separation_steps())

        #Transfer extraction solvent from_vessel to separation_vessel
        steps = self._get_initial_reaction_mixture_transfer_step()

        # Separate
        steps.extend(self._get_final_separate_phases_step())

        return steps

    def _get_multi_extract_steps(self):
        """Get full separation routine for >1 extractions."""
        # If necessary, Transfer from_vessel to separation_vessel
        steps = self._get_initial_reaction_mixture_transfer_step()

        # Add solvent
        steps.extend(self._get_add_solvent_step())

        # Stir separator
        steps.extend(self._get_stir_separator_before_separation_steps())

        for _ in range(self.repeats - 1):
            # Separate phases, and make sure waste phase ends up back in
            # separator
            steps.extend(self._get_multi_extract_loop_separate_phases())

            # Add more solvent
            steps.extend(self._get_add_solvent_step())

            # Stir
            steps.extend(self._get_stir_separator_before_separation_steps())

            # separator
            steps.extend(self._get_multi_extract_loop_separate_phases())

        steps.extend(self._get_final_separate_phases_step())
        return steps

    ####################################
    #  Abstract Method implementations #
    ####################################

    def sanity_checks(self, graph: MultiDiGraph) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        return [
            SanityCheck(
                condition=not self.solvent or self.solvent_volume > 0,
                error_msg='Solvent volume must be greater than 0 mL if solvent\
                    specified.'),

            SanityCheck(
                condition=self.repeats > 0,
                error_msg=f'Separate `repeats` property must be > 1.\
                    {self.repeats} is an invalid value.')
        ]

    def human_readable(self, language: str = 'en') -> str:
        """Get the human-readbale text for the step, based on localisation

        Args:
            language (str, optional): Localisation language. Defaults to 'en'.

        Returns:
            str: HUman-readable text for the step
        """
        props = self.formatted_properties()


        phases = ['bottom', 'top']
        # Remember True == 1 and False == 0
        props['product_phase'] = phases[not self.product_phase]

        try:
            s = HUMAN_READABLE_STEPS['Separate (wash)'][language].format(
                **props)
            return s[0].upper() + s[1:]
        except KeyError:
            return self.name

    def scale(self, scale: float):
        """Scale volumes and/or masses by a given factor

        Args:
            scale (float): Scaling factor
        """
        if self.solvent_volume is not None:
            self.solvent_volume *= scale
    
    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """

        return {
            'separation_vessel': {
                'separator': True,
            }
        }
        
