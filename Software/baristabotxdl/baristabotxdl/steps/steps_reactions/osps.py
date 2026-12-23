"""
.. module:: steps_reactions.osps
    :platforms: Unix, Windows
    :synopsis: XDL Step to represent a oliognoclueotide synthesis
    in reactionware
"""

# External
from typing import Any, Optional

from networkx import MultiDiGraph

# XDL
from xdl.steps import Async, Await, Step
from xdl.steps.base_steps import AbstractStep
from xdl.steps.special_steps import Repeat

from baristabotxdl.constants import CHEMPUTER_WASTE, OSPS_STIRRING_SPEED
from baristabotxdl.steps.base_step import ChemputerStep
from baristabotxdl.steps.steps_base import CMove
from baristabotxdl.steps.steps_synthesis import Add, Dry, Filter, HeatChill
from baristabotxdl.steps.steps_utility import BubbleSolution, Purge, Wait
from baristabotxdl.utils.execution import (
    get_nearest_node,
    get_nucleobases_pumps,
    get_pneumatic_controller,
)


class OSPS(ChemputerStep, AbstractStep):
    """Step representing a Oligonucleotide Solid Phase Synthesis
    reaction.

    Args:
        vessel_volume (float): mL of the main module flask.
        Resin (str): Type of solid resin used in the synthesis.
        resin_loading (float): loading of functionalities in the resin in mmol/g.
        resin_functionality (str): Functional groups in the resin.
        molecular_weight (int): molecular weight of in the resin.
        scale (float): scale for the reaction in mmol
        sequence (list): Sequence of amino acids for coupling.
    """

    DEFAULT_PROPS = {
        "vessel": "filter",
        "vessel_volume": "30 mL",
        "solvent": "ACN",
        "pulse_time": "0.1 seconds",
        "sleep_time": "10 seconds",
        # Deprotection
        "deprotection_solvent": "TCA",
        "deprotection_volume": "2.0 mL",
        "deprotection_time": "300 seconds",
        # Coupling
        "coupling_agent": "TCT",
        "coupling_agent_volume": "1.0 mL",
        "mixing_time": "120 seconds",
        "coupling_time": "450 seconds",
        "nucleobase_volume": "1.0 mL",
        # Capping
        "cap_mix_a_volume": "1.5 mL",
        "cap_mix_b_volume": "1.5 mL",
        "capping_time": "300 seconds",
        # Oxidation
        "oxidant": "0.1M Iodine",
        "oxidation_volume": "2.0 mL",
        "oxidation_time": "300 seconds",
        # Washing
        "washing_volume": "2.5 mL",
        "washing_time": "60 seconds",
        "deprotection_washing": "DCM",
        "washing_solvent": "ACN",
        # Cleavage
        "cleavage_solvent": "ammonia",
        "cleavage_time": "2 hrs",
        "oligo_deprotection": "12 hrs",
        "oligo_temperature": "55",
        "cleavage_volume": "5 mL",
        # Priming
        "priming_volume": "1 mL",
    }

    PROP_TYPES = {
        "vessel": str,
        "vessel_volume": float,
        "resin": str,
        "resin_loading": float,
        "mmol": float,
        "sequence": list,
        "solvent": str,
        "pneumatic_controller": str,
        "pneumatic_controller_port": str,
        "port": str,
        "waste_vessel": str,
        "pulse_time": float,
        "sleep_time": float,
        # Deprotection
        "deprotection_solvent": str,
        "deprotection_volume": float,
        "deprotection_time": float,
        # Coupling
        "coupling_agent": str,
        "coupling_agent_volume": float,
        "mixing_time": float,
        "coupling_time": float,
        "nucleobase_volume": float,
        "nucleobase_pumps": "json",
        # Capping
        "cap_mix_a_volume": float,
        "cap_mix_b_volume": float,
        "capping_time": float,
        # Oxidation
        "oxidant": str,
        "oxidation_volume": float,
        "oxidation_time": float,
        # Washing
        "washing_volume": float,
        "washing_time": float,
        "deprotection_washing": str,
        "washing_solvent": str,
        # Cleavage
        "cleavage_solvent": str,
        "cleavage_volume": float,
        "cleavage_time": float,
        "oligo_deprotection": float,
        "oligo_temperature": float,
        # Priming
        "priming_volume": float,
    }

    INTERNAL_PROPS = [
        "pneumatic_controller",
        "pneumatic_controller_port",
        "port",
        "waste_vessel",
    ]

    def __init__(
        self,
        mmol: float,
        sequence: list[str],
        resin_loading: float,
        vessel_volume: Optional[float] = "default",
        vessel: Optional[str] = "default",
        resin: Optional[str] = None,
        resin_functionality: Optional[str] = None,
        port: Optional[str] = None,
        solvent: str = "default",
        pulse_time: float = "default",
        sleep_time: float = "default",
        # Deprotection
        deprotection_solvent: str = "default",
        deprotection_volume: float = "default",
        deprotection_time: float = "default",
        # Coupling
        coupling_agent: str = "default",
        coupling_agent_volume: float = "default",
        mixing_time: float = "default",
        coupling_time: float = "default",
        nucleobase_volume: float = "default",
        nucleobase_pumps: Optional[dict] = None,
        # Capping
        cap_mix_a_volume: float = "default",
        cap_mix_b_volume: float = "default",
        capping_time: float = "default",
        # Oxidation
        oxidant: str = "default",
        oxidation_volume: float = "default",
        oxidation_time: float = "default",
        # Washing
        washing_solvent: str = "default",
        deprotection_washing: str = "default",
        washing_time: float = "default",
        washing_volume: float = "default",
        # Cleavage
        cleavage_solvent: str = "default",
        cleavage_volume: str = "default",
        cleavage_time: float = "default",
        oligo_deprotection: float = "default",
        oligo_temperature: float = "default",
        # Priming
        priming_volume: float = "default",
        # Internal properties
        waste_vessel: Optional[str] = None,
        pneumatic_controller: str = None,
        pneumatic_controller_port: str = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepare the current step for execution. Sets all relevant
        information before being executed.

        Args:
            graph (MultiDiGraph): Chemputer graph
        """

        # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            (
                self.pneumatic_controller,
                self.pneumatic_controller_port,
            ) = get_pneumatic_controller(graph, self.vessel)

        # Obtain waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(graph, self.vessel, CHEMPUTER_WASTE)

        if not self.nucleobase_pumps:
            self.nucleobase_pumps = get_nucleobases_pumps(graph, self.vessel)

    def get_steps(self) -> list[Step]:
        """Get the series of steps/base steps to perform.

        Returns:
            List[Step]: Steps to be executed including:
                - Swelling step
                - Deprotection step
                - Coupling step
                - Cleavage
                - Precipitation
        """
        steps = []

        # Initialize the steps
        steps.extend(self.initialize_steps())

        # Process each nucleobase in the sequence
        for nucleobase in reversed(self.sequence[:-1]):
            steps.extend(self.process_nucleobase(nucleobase))

        # Final deprotection steps
        steps.extend(self.final_deprotection())

        # Cleavage from solid support
        steps.extend(self.cleavage())

        return steps

    def initialize_steps(self) -> list[Step]:
        """Initialize steps including purging and priming lines."""
        steps = [
            Purge(vessel="filter"),
            *self.prime_lines(),
            self.wash_resin(washing_solvent=self.washing_solvent, washes=2, dry=True),
        ]
        return steps

    def process_nucleobase(self, nucleobase: str) -> list[Step]:
        """Process a single nucleobase including deprotection, coupling,
        and washing steps."""
        steps = []
        steps.extend(self.perform_deprotection())
        steps.extend(self.perform_coupling(nucleobase))
        steps.extend(self.perform_washing(nucleobase))
        steps.extend(self.oxidation_step())
        steps.extend(self.perform_additional_washing())
        steps.extend(self.capping_step())
        steps.extend(self.perform_final_washing())
        return steps

    def perform_deprotection(self) -> list[Step]:
        """Perform deprotection steps."""
        return [self.deprotection_step(collect=False) for _ in range(3)]

    def perform_coupling(self, nucleobase: str) -> list[Step]:
        """Perform coupling step for the given nucleobase."""
        return [self.coupling_step(nucleobase)]

    def perform_washing(self, nucleobase: str) -> list[Step]:
        """Perform washing steps based on nucleobase type."""
        washing_solvent, through = (
            ("ACN 2", "tricont_8") if nucleobase in ["A", "G"] else ("ACN", "tricont_7")
        )
        return [
            self.wash_resin(washing_solvent=washing_solvent, washes=3, through=through)
        ]

    def perform_additional_washing(self) -> list[Step]:
        """Perform additional washing step after oxidation."""
        return [self.wash_resin(washing_solvent="ACN 3", washes=3, through="tricont_1")]

    def perform_final_washing(self) -> list[Step]:
        """Perform final washing step after capping."""
        return [self.wash_resin(washing_solvent="ACN 2", washes=3, through="tricont_3")]

    def final_deprotection(self) -> list[Step]:
        """Perform final deprotection steps."""
        return [self.deprotection_step(collect=False) for _ in range(3)]

    def prime_lines(self) -> list[Step]:
        """Step to prime lines and fill the pumpling lines."""
        steps = [
            CMove(
                from_vessel=self.deprotection_solvent,
                to_vessel="waste_3",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.coupling_agent,
                to_vessel="waste_4",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel="CapA",
                to_vessel="waste_4",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel="CapB",
                to_vessel="waste_3",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.oxidant,
                to_vessel="waste_2",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel="A",
                to_vessel="waste_5",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel="G",
                to_vessel="waste_5",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel="T",
                to_vessel="waste_6",
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel="C",
                to_vessel="waste_6",
                volume=self.priming_volume,
            ),
        ]

        # Add backbone cleaning
        steps.extend(
            self.bakcbone_cleaning(solvent="ACN", waste="waste_5", cleaner=True)
        )

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))
        steps.append(Await(pid="backbone-cleaning3"))

        steps.extend(
            self.bakcbone_cleaning(solvent="ACN 2", waste="waste_2", cleaner=True)
        )
        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))
        steps.append(Await(pid="backbone-cleaning3"))

        return steps

    def wash_resin(
        self, washing_solvent: str, washes: int = 3, dry=True, through=None
    ) -> list[Step]:
        """Step to wash resin with specified solvent."""
        steps = [
            Repeat(
                repeats=washes,
                children=[
                    # Add solvent (Speed to 25 to avoid syringe blocking)
                    Add(
                        vessel=self.vessel,
                        reagent=washing_solvent,
                        volume=self.washing_volume,
                        prime=False,
                        stir=False,
                        through_pump=through,
                    ),
                    # Bubble inert gas for 15 seconds
                    BubbleSolution(
                        vessel=self.vessel,
                        pulse=True,
                        waiting_time=self.washing_time,
                        pulse_time=self.pulse_time,
                        sleep_time=self.sleep_time,
                    ),
                    # Drain contents to collector
                    Filter(vessel="filter", volume="5 mL", removes=1),
                ],
            )
        ]

        if dry:
            # Dry/Purge
            steps.append(Dry(vessel="filter", time="60", removes=None))

        return steps

    def deprotection_step(self, collect=False) -> list[Step]:
        """Deprotection step."""

        steps = [
            # Add TCA
            Add(
                vessel=self.vessel,
                reagent=self.deprotection_solvent,
                volume=self.deprotection_volume,
                stir=False,
                prime=False,
            )
        ]

        # Add backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent="ACN 2", waste="waste_4"))

        # bubble inert gas for 10 seconds
        steps.append(
            BubbleSolution(
                vessel=self.vessel,
                pulse=True,
                waiting_time=self.deprotection_time,
                pulse_time=self.pulse_time,
                sleep_time=self.sleep_time,
            )
        )

        if collect:
            # Filter contents to collector_1
            steps.append(Filter(vessel="filter", volume="5 mL", removes=None))
            steps.append(
                CMove(
                    from_vessel="collector",
                    to_vessel="collection",
                    volume="5 mL",
                    repeats="2",
                )
            )

        else:
            # Filter contents to collector_1
            steps.append(Filter(vessel="filter", volume="5 mL", removes=1))

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))

        return steps

    def coupling_step(self, nucleobase) -> list[Step]:
        """Coupling step for each amino acid in the peptide list."""
        if self.nucleobase_pumps:
            for base, syringe in self.nucleobase_pumps.items():
                if base == nucleobase:
                    pump = syringe
        else:
            steps = []
            return steps

        steps = [
            # Wet support with activator
            Add(
                reagent=self.coupling_agent,
                vessel=self.vessel,
                volume="1.5 mL",
                prime=False,
                stir=False,
            )
        ]

        # Remove actibator from the cartridge
        steps.append(
            Async(
                pid="filter-solution",
                children=[
                    Wait(time="5 seconds"),
                    Filter(vessel="filter", volume="5 mL", removes="1"),
                ],
            )
        )

        steps.extend(
            [
                # Move nucleobase to the pump
                CMove(
                    from_vessel=nucleobase,
                    to_vessel=pump,
                    volume=self.nucleobase_volume,
                ),
                # Move activator to the pump
                CMove(
                    from_vessel=self.coupling_agent,
                    to_vessel=pump,
                    volume=self.coupling_agent_volume,
                ),
                # Wait for 2 mins
                Wait(time=self.mixing_time),
            ]
        )

        # Wait for backbone cleaning
        steps.append(Await(pid="filter-solution"))

        # Add solution to vessel
        steps.append(
            Add(
                reagent=pump,
                vessel=self.vessel,
                volume=self.coupling_agent_volume + self.nucleobase_volume,
                prime=False,
                stir=False,
                reagent_vessel=pump,
            )
        )

        # Add backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent="ACN", waste="waste_5"))

        # bubble inert gas for 10 seconds
        steps.append(
            Async(
                pid="bubble-solution",
                children=[
                    BubbleSolution(
                        vessel=self.vessel,
                        pulse=True,
                        waiting_time=self.washing_time,
                        pulse_time=self.pulse_time,
                        sleep_time=self.sleep_time,
                    )
                ],
            )
        )

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))

        # Add backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent="ACN 2", waste="waste_5"))

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))

        # Wait for reaction to be finished
        steps.append(Await(pid="bubble-solution"))

        # Drain contents to collector_1
        steps.append(Filter(vessel="filter", volume="5 mL", removes="1"))

        return steps

    def capping_step(self) -> list[Step]:
        """Add capping agents."""
        steps = []
        steps.extend(
            [
                # Move nucleobase to the pump
                CMove(
                    from_vessel="CapA",
                    to_vessel="tricont_3",
                    volume=self.cap_mix_a_volume,
                ),
                # Move activator to the pump
                CMove(
                    from_vessel="CapB",
                    to_vessel="tricont_3",
                    volume=self.cap_mix_b_volume,
                ),
                # Wait for 30 seconds
                Wait(time="5 seconds"),
                # Add solution to cartrdige
                Add(
                    reagent="tricont_3",
                    vessel=self.vessel,
                    volume=self.cap_mix_a_volume + self.cap_mix_b_volume,
                    prime=False,
                    stir=False,
                    reagent_vessel="tricont_3",
                ),
            ]
        )

        # Add backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent="ACN 2", waste="waste_4"))

        # bubble inert gas for 10 seconds
        steps.append(
            Async(
                pid="bubble-solution",
                children=[
                    BubbleSolution(
                        vessel=self.vessel,
                        pulse=True,
                        waiting_time=self.washing_time,
                        pulse_time=self.pulse_time,
                        sleep_time=self.sleep_time,
                    )
                ],
            )
        )

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))

        # Add backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent="ACN 3", waste="waste_3"))

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))

        # Wait for reaction to be finished
        steps.append(Await(pid="bubble-solution"))

        # Drain contents to collector_1
        steps.append(Filter(vessel="filter", volume="5 mL", removes="1"))

        return steps

    def oxidation_step(self) -> list[Step]:
        """Cleavege peptide from resin."""
        steps = [
            # Add Iodine
            Add(
                vessel=self.vessel,
                reagent=self.oxidant,
                volume=self.oxidation_volume,
                prime=False,
                stir=False,
                stir_speed=OSPS_STIRRING_SPEED,
            )
        ]

        # Add backbone cleaning
        steps.extend(
            self.bakcbone_cleaning(solvent="ACN 3", waste="waste_2", cleaner=True)
        )

        # bubble inert gas for 10 seconds
        steps.append(
            Async(
                pid="bubble-solution",
                children=[
                    BubbleSolution(
                        vessel=self.vessel,
                        pulse=True,
                        waiting_time=self.washing_time,
                        pulse_time=self.pulse_time,
                        sleep_time=self.sleep_time,
                    )
                ],
            )
        )

        # Wait for backbone cleaning
        steps.append(Await(pid="backbone-cleaning"))
        steps.append(Await(pid="backbone-cleaning2"))
        steps.append(Await(pid="backbone-cleaning3"))

        # Wait for reaction to be finished
        steps.append(Await(pid="bubble-solution"))

        # Drain contents to collector_1
        steps.append(Filter(vessel="filter", volume="5 mL", removes="1"))

        return steps

    def cleavage(self) -> list[Step]:
        """Cleavage oligonucleotide from the solid support using
        ammonium hydroxide."""

        steps = [
            # Add ammonia
            Add(
                vessel=self.vessel,
                reagent=self.cleavage_solvent,
                volume=self.cleavage_volume,
                stir=False,
                priming_volume=self.priming_volume,
            )
        ]

        # Stir for 2 hrs
        steps.append(Wait(time=self.cleavage_time, vessel=self.vessel))

        # Filter but do not remove
        steps.append(Filter(vessel="filter", removes=None))

        # Add ammonia
        steps.append(
            Add(
                vessel=self.vessel,
                reagent=self.cleavage_solvent,
                volume=self.cleavage_volume,
                stir=False,
                prime=False,
                priming_volume=self.priming_volume,
            )
        )

        # Filter but do not remove
        steps.append(Filter(vessel="filter", removes=None))

        # Heat to 55C for 12 hours
        steps.append(
            HeatChill(
                vessel="collector",
                temp=self.oligo_temperature,
                time=self.oligo_deprotection,
            )
        )

        return steps

    def bakcbone_cleaning(
        self, solvent: str, waste: str, cleaner: bool = False
    ) -> list[Step]:
        """Backbone cleaning step."""

        if cleaner:
            steps = [
                Async(
                    pid="backbone-cleaning",
                    children=[
                        CMove(
                            from_vessel=solvent,
                            to_vessel=waste,
                            aspiration_speed=40,
                            move_speed=25,
                            dispense_speed=40,
                            volume=2,
                        )
                    ],
                ),
                Async(
                    pid="backbone-cleaning2",
                    children=[
                        Wait(time="40 seconds"),
                        CMove(
                            from_vessel=solvent,
                            to_vessel=waste,
                            aspiration_speed=40,
                            move_speed=25,
                            dispense_speed=40,
                            volume=2,
                        ),
                    ],
                ),
                Async(
                    pid="backbone-cleaning3",
                    children=[
                        Wait(time="100 seconds"),
                        CMove(
                            from_vessel=solvent,
                            to_vessel=waste,
                            aspiration_speed=40,
                            move_speed=25,
                            dispense_speed=40,
                            volume=2,
                        ),
                    ],
                ),
            ]

            return steps

        else:
            steps = [
                Async(
                    pid="backbone-cleaning",
                    children=[
                        CMove(
                            from_vessel=solvent,
                            to_vessel=waste,
                            aspiration_speed=40,
                            move_speed=25,
                            dispense_speed=40,
                            volume=2,
                        )
                    ],
                ),
                Async(
                    pid="backbone-cleaning2",
                    children=[
                        Wait(time="50 seconds"),
                        CMove(
                            from_vessel=solvent,
                            to_vessel=waste,
                            aspiration_speed=40,
                            move_speed=25,
                            dispense_speed=40,
                            volume=2,
                        ),
                    ],
                ),
            ]

            return steps

    @property
    def requirements(self) -> dict[str, dict[str, Any]]:
        """Get any requirements this step needs.

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """
        return {
            "vessel": {
                "sequence": self.sequence,
            }
        }
