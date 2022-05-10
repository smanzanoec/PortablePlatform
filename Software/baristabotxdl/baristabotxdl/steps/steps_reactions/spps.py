"""
.. module:: steps_reactions.spps
    :platforms: Unix, Windows
    :synopsis: XDL Step to represent a SPPS in reactionware

"""

from typing import Optional, List, Dict, Any

from xdl import steps

from ..steps_synthesis import (
    Add,
    HeatChill,
    Dry,
    WashSolid,
    Filter,
)
from ..steps_utility import (
    Transfer,
    Wait,
    Stir,
)
from ..steps_base import (
    CSwitchStirrer
)
from baristabotxdl.steps.steps_base import(
    CMove
)

from xdl.steps import Step, Await, Async
from xdl.steps.special_steps import Repeat

from xdl.steps.base_steps import AbstractStep
from ..base_step import ChemputerStep

from ...constants import CHEMPUTER_WASTE, AMINO_ACIDS, SPPS_STIRRING_SPEED
from xdl.utils.misc import SanityCheck
from networkx import MultiDiGraph
from ...utils.execution import (
    get_pneumatic_controller,
    get_nearest_node,
    get_trap_waste,
    get_waste_vessel
)

# Class must inherit AbstractStep, ChemputerStep
class SPPS(ChemputerStep, AbstractStep):
    """
    Step representing a Solid Phase Pepetide Synthesis (SPPS) Reaction.

    Args:
        vessel_volume (float): mL of the main module flask.
        
        Resin (str): Type of solid resin used in the synthesis.
        
        resin_loading (float): loading of functionalities in the resin in mmol/g.
        
        resin_functionality (str): Functional groups in the resin.
        
        molecular_weight (int): molecular weight of in the resin.

        product_weight (int): ???

        quantity (float): amount of resin needed for the specified scale. This depens on scale and resin loading.

        scale (float): scale for the reaction in mmol

        sequence (list): Sequence of amino acids for coupling.  
    """

    DEFAULT_PROPS = {
        'vessel':'filter',
        'vessel_2': 'filter_2',
        'vessel_volume': '30 mL',
        'priming_volume': '1 mL',
        
        # Swelling
        'solvent': 'DMF',
        'swelling_volume': '9 mL',
        'swelling_time': '1 hrs',
        'washing_time': '45 seconds',
        'drying_time_dcm': "30 mins",
        
        # Deprotection
        'deprotection_solvent': '20 v/v piperidine',
        'deprotection_volume': '9 mL',
        'deprotection_time': '3 mins',
        
        # Coupling
        'coupling_agent': "HBTU",
        'base':'DIPEA',
        'base_concentration':'2.0',
        'amino_acid_concentration':'0.5',
        'coupling_concentration':'0.5',
        'coupling_time': '1 hrs',
        'coupling_volume': None,
        'amino_acid_volume': None,
        'base_volume': None,
        
        # Cleavage
        'pre_cleavage_solvent': 'DCM',
        'cleavage_solution': 'cleavage solution',
        'cleavage_tips': 'TIPS',
        'cleavage_tips_volume': '0.6 mL',
        'cleavage_water': 'water',
        'cleavage_water_volume': '0.6 mL',
        'cleavage_acid': 'TFA',
        'cleavage_acid_volume': '19 mL',
        'cleavage_volume': '10 mL',
        'cleavage_time': '3 hrs',
        
        # Precipitation
        'precipitation_solvent': 'diethyl ether',
        'precipitation_volume': '25 mL',
        'precipitation_temp': '0',
        'precipitation_time': '3 hrs',
        'precipitation_washes': '3',
        'washes_volume': '5 mL',

        # Drying
        'drying_time': '2 hrs',

        # Collection
        'collection_solvent_1':'acetonitrile',
        'collection_solvent_1_volume':'2 mL',
        'collection_solvent_2':'water',
        'collection_solvent_2_volume':'8 mL',
        'stirring_time': '10 mins'
        
    }

    PROP_TYPES = {
        'vessel': str,
        'vessel_2': str,
        'vessel_volume': float,
        'priming_volume': float,
        'mmol': float,
        'sequence': list,
        'molecular_weight': int,
        'product_weight': float,
        'quantity': float,
        'resin_loading': float,
        
        # Swelling
        'solvent': str,
        'swelling_volume': float,
        'swelling_time': float,
        'washing_time': float,
        'drying_time_dcm': float,
        
        # Deprotection
        'deprotection_solvent': str,
        'deprotection_volume': float,
        'deprotection_time': float,
        
        # Coupling
        'coupling_agent': str,
        'base': str,
        'base_concentration': float,
        'amino_acid_concentration': float,
        'coupling_concentration': float,
        'coupling_time': float,
        'coupling_volume': str,
        'amino_acid_volume': float,
        'base_volume': float,
        
        # Cleavage
        'pre_cleavage_solvent': str,
        'cleavage_solution': str,
        'cleavage_tips': str,
        'cleavage_tips_volume': float,
        'cleavage_water': str,
        'cleavage_water_volume': float,
        'cleavage_acid': str,
        'cleavage_acid_volume': float,
        'cleavage_volume': float,
        'cleavage_time': float,
        
        # Precipitation
        'precipitation_solvent': str,
        'precipitation_volume': float,
        'precipitation_temp': float,
        'precipitation_time': float,
        'precipitation_washes': float,
        'washes_volume': float,

        # Drying
        'drying_time': float,

        # Collection
        'collection_solvent_1':str,
        'collection_solvent_1_volume':float,
        'collection_solvent_2': str,
        'collection_solvent_2_volume':float,
        'stirring_time': float,
        
        # Internal properties
        'waste_vessel': str,
        'port': int,
        'trap': str,
        'pneumatic_controller': str,
        'pneumatic_controller_port': str,
    }

    INTERNAL_PROPS = [
        'pneumatic_controller',
        'pneumatic_controller_port',
        'trap',
        'port',
        'waste_vessel',
        'coupling_volume',
        'amino_acid_volume',
        'base_volume'
    ]

    def __init__(
        self,
        # Sequence
        mmol: float,
        sequence: List[str],
        resin_loading: float,
        resin: Optional[str] = None,
        resin_functionality: Optional[str] = None,
        molecular_weight: Optional[str] = None,
        product_weight: Optional[float] = None,
        quantity: Optional[float] = None,

        vessel: Optional[str] = 'default',
        vessel_2: Optional[str] = 'default',
        vessel_volume: Optional[float] = 'default',
        priming_volume: float = 'default',
        
        # Swelling
        solvent: str = 'default',
        swelling_volume: float = 'default',
        swelling_time: float = 'default',
        washing_time: float = 'default',
        drying_time_dcm: float = 'default',
        
        # Deprotection
        deprotection_solvent: str = 'default',
        deprotection_volume: float = 'default',
        deprotection_time: float = 'default',
        
        # Coupling
        coupling_agent: str = 'default',
        base: str = 'default',
        base_concentration: float = 'default',
        amino_acid_concentration: float = 'default',
        coupling_concentration: float = 'default',
        coupling_time: float = 'default',
        coupling_volume: float = 'default',
        amino_acid_volume: float = 'default',
        base_volume: float = 'default',
        
        # Cleavage
        pre_cleavage_solvent: str = 'default',
        cleavage_solution: str = 'default',
        cleavage_tips: str = 'default',
        cleavage_tips_volume: float = 'default',
        cleavage_water: str = 'default',
        cleavage_water_volume: float = 'default',
        cleavage_acid: str = 'default',
        cleavage_acid_volume: float = 'default',
        cleavage_volume: float = 'default',
        cleavage_time: float = 'default',
        
        # Precipitation
        precipitation_solvent: str = 'default',
        precipitation_volume: float = 'default',
        precipitation_temp: float = 'default',
        precipitation_time: float = 'default',
        precipitation_washes: float = 'default',
        washes_volume: float = 'default',

        # Drying
        drying_time: float = 'default',

        # Collection
        collection_solvent_1:str = 'default',
        collection_solvent_1_volume:float = 'default',
        collection_solvent_2: str = 'default',
        collection_solvent_2_volume:float = 'default',
        stirring_time: float = 'default',
        
        # Internal properties
        waste_vessel: Optional[str] = None,
        port: Optional[str] = None,
        trap: Optional[str] = None,
        pneumatic_controller: Optional[str] = None,
        pneumatic_controller_port: Optional[str] = None,
        **kwargs,
    ) -> None:
        super().__init__(locals())

    def on_prepare_for_execution(self, graph: MultiDiGraph):
        """Prepare the current step for execution.
        Sets all relevant information before being executed.

        Args:
            graph (MultiDiGraph): Chemputer graph
        """

        # Obtain pneumatic controller if not defined
        if not self.pneumatic_controller:
            self.pneumatic_controller, self.pneumatic_controller_port =\
                get_pneumatic_controller(graph, self.vessel, self.port)
        
         # Obtain the trap vessel if not defined
        if not self.trap:
            self.trap, _ = get_trap_waste(graph)
        
        # Obtain waste vessel if not defined
        if not self.waste_vessel:
            self.waste_vessel = get_nearest_node(
                graph, self.vessel, CHEMPUTER_WASTE)

        # based on the scale, resin loading and amino acid concentration calculate volumes
        self.amino_acid_volume = (4 * self.mmol) / self.amino_acid_concentration
        self.coupling_volume = (4 * self.mmol) / self.coupling_concentration
        self.base_volume = (8 * self.mmol) / self.base_concentration
        
        # Calculate resin needed
        molar_mass = 0
        for amino_acid in self.sequence:
            molar_mass += AMINO_ACIDS[amino_acid]
        # Remove waters from coupling
        molar_mass -= (len(self.sequence)-1)*18.015

        self.quantity = self.resin_loading * self.mmol
        

    def get_steps(self) -> List[Step]:
        """Get the series of steps/base steps to perform.

        Returns:
            List[Step]: Steps to be executed.
            Swelling step
            Deprotection step
            Coupling step
            Cleavage
            Precipitation
        """
        steps = []

        # Swell resin
        steps.extend(self.swelling_step())

        # Prime lines
        steps.extend(self.prime_lines())

        # Do sequence
        for amino_acid in reversed(self.sequence[:-1]):
            # Deprotection with piperidine
            steps.extend(self.deprotection_step())

            # Wash resin 5 times with DMF
            steps.extend(self.wash_resin(washing_solvent=self.solvent))
            
            # Add amino acid, hbtu and dipea and stir for 1h
            steps.extend(self.coupling_step(amino_acid))

            # Wash resin 5 times with DMF
            steps.extend(self.wash_resin(washing_solvent=self.solvent))

        # Last deprotection
        steps.extend(self.deprotection_step())
        
        # # Last wash
        steps.extend(self.wash_resin(washing_solvent=self.solvent))
        
        # Pre cleavage wash with DCM
        steps.extend(self.wash_resin(washing_solvent=self.pre_cleavage_solvent))
        
        # Do cleavage
        steps.extend(self.cleavage_step())
        
        # Do precipitaion
        steps.extend(self.precipitation_step())
        
        # Dissolve peptide for collection
        steps.extend(self.collection_step())

        return steps    

    def prime_lines(self) -> List[Step]:
        """
        Step to prime lines and fill the pumpling lines
        """
        steps = [
            CMove(
                from_vessel=self.deprotection_solvent,
                to_vessel="waste_3",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.coupling_agent,
                to_vessel="waste_3",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.base,
                to_vessel="waste_3",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.cleavage_tips,
                to_vessel="waste_2",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.cleavage_water,
                to_vessel="waste_2",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel=self.cleavage_acid,
                to_vessel="waste_2",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel='V',
                to_vessel="waste_4",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel='G',
                to_vessel="waste_4",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel='S',
                to_vessel="waste_4",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel='K',
                to_vessel="waste_4",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel='F',
                to_vessel="waste_4",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume=self.priming_volume,
            ),
            CMove(
                from_vessel='DMF-2',
                to_vessel="waste_2",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume="2 mL",
                repeats="2"
            ),
            CMove(
                from_vessel='DMF',
                to_vessel="waste_4",
                aspiration_speed=25,
                move_speed=25,
                dispense_speed=25,
                volume="2 mL",
                repeats="2"
            ),
        ]

        # Wait for swelling
        steps.append(Await(pid='swelling'))

        return steps
        
    def swelling_step(self) -> List[Step]:
        """
        Resin swelling step
        """    
        
        steps = [
            # Add DMF to swell the resin
            Add(
                vessel=self.vessel,
                reagent=self.solvent,
                volume=self.swelling_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED),
        ]

        # Stir for 1h
        steps.append(
            Async(
                pid="swelling",
                children=[
                    Wait(
                time=self.swelling_time,
                vessel=self.vessel),
                    Filter(
                filter_vessel=self.vessel,
                removes=1)
                ]
            )
        )

        return steps

    def wash_resin(self, washing_solvent:str) -> List[Step]:
        """
        Step to wash resin with specified solvent
        """
        substeps = [Repeat(repeats=5,
                        children=[
                            # Add solvent (Speed to 25 to avoid syringe blocking)
                            Add(
                                vessel=self.vessel,
                                reagent=washing_solvent,
                                volume=self.deprotection_volume,
                                prime=False,
                                stir=True,
                                stir_speed=SPPS_STIRRING_SPEED
                            ),

                            # Stir for 45 seconds
                            Wait(
                                time=self.washing_time,
                                vessel=self.vessel
                            ),
                            
                            # Drain contents to collector
                            Filter(filter_vessel=self.vessel, removes='1'),
                    ])
            ]
        # If solvent is DCM, dry resin for 30 mins
        if washing_solvent == self.pre_cleavage_solvent:
            substeps.append(
                Dry(
                    vessel=self.vessel,
                    time=self.drying_time_dcm))
            
            return substeps

        # If solvent is DMF, no drying
        else:
            return substeps
            
    def deprotection_step(self) -> List[Step]:
        """
        Deprotection step
        """    
        steps = [
            # Add piperidine
            Add(
                vessel=self.vessel,
                reagent=self.deprotection_solvent,
                volume=self.deprotection_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED,
                prime=False,
            ),
            
            # Stir for 3 mins
            Wait(
                time=self.deprotection_time,
                vessel=self.vessel
                ),
            
            # Filter contents to collector_1
            Filter(filter_vessel=self.vessel, removes='1'),

            # Add piperidine
            Add(
                vessel=self.vessel,
                reagent=self.deprotection_solvent,
                volume=self.deprotection_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED,
                prime=False,
            ),
            # Stir for 12 mins
            Async(
                pid="deprotection",
                children=[
                    Wait(
                        time=self.deprotection_time*4,
                        vessel=self.vessel)
                ]
            )
        ]

        # Backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent='DMF', waste='waste_3'))

        # Wait for deprotection
        steps.append(Await(pid='deprotection'))

        # Wait for backbone cleaning
        steps.append(Await(pid='backbone-cleaning'))
        steps.append(Await(pid='backbone-cleaning2'))
        steps.append(Await(pid='backbone-cleaning3'))

        # Drain contents to collector_1
        steps.append(Filter(filter_vessel=self.vessel, removes='1'))

        return steps

    def coupling_step(self, amino_acid) -> List[Step]:
        """
        Coupling step for each amino acid in the peptide list
        """    

        steps = []

        steps = [
            # Add amino acid
            Add(
                vessel=self.vessel,
                reagent=amino_acid,
                volume=self.amino_acid_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED,
                prime=False,)
        ]

        # Add coupling agent
        steps.append(
            Add(
                vessel=self.vessel,
                reagent=self.coupling_agent,
                volume=self.coupling_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED,
                prime=False,)
        )

        # Add base
        steps.append(
            Add(
                vessel=self.vessel,
                reagent=self.base,
                volume=self.base_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED,
                prime=False,)
            )
           
        # Stir for 1h
        steps.append(
            Async(
                pid="coupling",
                children=[
                    # Add nucleobase
                    Wait(
                        time=self.coupling_time,
                        vessel=self.vessel)
                ]
            )
        )
            
        # Backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent='DMF', waste='waste_4'))

        # Wait for backbone cleaning
        steps.append(Await(pid='backbone-cleaning'))
        steps.append(Await(pid='backbone-cleaning2'))
        steps.append(Await(pid='backbone-cleaning3'))

        # Backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent='DMF-2', waste='waste_3'))
        
        # Wait for backbone cleaning
        steps.append(Await(pid='backbone-cleaning'))
        steps.append(Await(pid='backbone-cleaning2'))
        steps.append(Await(pid='backbone-cleaning3'))

        # Wait for coupling to be done
        steps.append(Await(pid='coupling'))

        # Drain contents to collector_1
        steps.append(
            Filter(filter_vessel=self.vessel, removes='1')
        )

        return steps


    def cleavage_step(self) -> List[Step]:
        """
        Cleavege peptide from resin
        """    
        
        steps = [
            # Turn on small stirrer
            CSwitchStirrer(
                pneumatic_controller=self.pneumatic_controller,
                on=True
            ),
            
            # Prepare clevage solution
            Add(
                vessel=self.cleavage_solution,
                reagent=self.cleavage_tips,
                volume=self.cleavage_tips_volume,
                prime=False,
            ),
            Add(
                vessel=self.cleavage_solution,
                reagent=self.cleavage_water,
                volume=self.cleavage_water_volume,
                prime=False,
            ),
            Add(
                vessel=self.cleavage_solution,
                reagent=self.cleavage_acid,
                volume=self.cleavage_acid_volume,
                prime=False,
            ),
            CMove(
                from_vessel=self.cleavage_solution,
                to_vessel=self.cleavage_solution,
                aspiration_speed=100,
                move_speed=80,
                dispense_speed=80,
                volume="12.5 mL",
                repeats="4",
            ),

            # Turn OFF small stirrer
            CSwitchStirrer(
                pneumatic_controller=self.pneumatic_controller,
                on=False
            ),

            # Add cleavage solution
            Add(
                vessel=self.vessel,
                reagent=self.cleavage_solution,
                volume=self.cleavage_volume,
                stir=True,
                stir_speed=SPPS_STIRRING_SPEED,
                priming_volume=self.priming_volume),
        ]

        # Backbone cleaning
        steps.extend(self.bakcbone_cleaning(solvent=self.collection_solvent_2, waste='waste_2'))

        # Stir for 3h
        steps.append(
            Wait(
                time=self.cleavage_time,
                vessel=self.vessel)
        )
        
        # Wait for backbone cleaning
        steps.append(Await(pid='backbone-cleaning'))
        steps.append(Await(pid='backbone-cleaning2'))
        steps.append(Await(pid='backbone-cleaning3'))

        return steps

    def precipitation_step(self) -> List[Step]:
        """
        Cleavege peptide from resin
        """    
        
        return [
            # Add ether
            Add(
                vessel=self.vessel_2,
                reagent=self.precipitation_solvent,
                volume=self.precipitation_volume,
            ),

            # Transfer contents to filter_2
            Transfer(
                from_vessel=self.vessel,
                to_vessel=self.vessel_2
            ),

            # Cool down the diethyl ether in reactor
            HeatChill(
                vessel=self.vessel_2,
                temp=self.precipitation_temp,
                time=self.precipitation_time
            ),
            
            # Filter peptide without removing waste
            Filter(filter_vessel=self.vessel_2, removes=None),

            # Collect liquid just in case filter didn't precipitate properly
            CMove(
                from_vessel='collector',
                to_vessel='collection',
                aspiration_speed=40,
                move_speed=40,
                dispense_speed=40,
                volume="12.5 mL",
                repeats="3",
            ),

            # Wash solid with diethylether
            WashSolid(
                vessel=self.vessel_2,
                solvent=self.precipitation_solvent,
                washes=self.precipitation_washes,
                volume=self.washes_volume),
            
            # Dry for 2 hours
            Dry(
                vessel=self.vessel_2,
                time=self.drying_time,
                removes=None)
        ]
    
    def collection_step(self) -> List[Step]:
        """
        Collect peptide
        """
    
        return [
            # Add ACN first to avoid aggregation
            Add(
                vessel=self.vessel_2,
                reagent=self.collection_solvent_1,
                volume=self.collection_solvent_1_volume,
                stir=True,
            ),

            # Add water
            Add(
                vessel=self.vessel_2,
                reagent=self.collection_solvent_2,
                volume=self.collection_solvent_2_volume,
            ),

            # Stir for 10 min to dissolve it
            Stir(
                vessel=self.vessel_2,
                time=self.stirring_time
            )
        ]

    def bakcbone_cleaning (self, solvent: str, waste: str) -> List[Step]:
        """
        Backbone cleaning step
        """    
        steps=[
            Async(
            pid="backbone-cleaning",
            children=[
                CMove(
                    from_vessel=solvent,
                    to_vessel=waste,
                    aspiration_speed=40,
                    move_speed=25,
                    dispense_speed=40,
                    volume=2)
            ]
        ),
        Async(
            pid="backbone-cleaning2",
            children=[
                Wait(time="30 seconds"),
                CMove(
                    from_vessel=solvent,
                    to_vessel=waste,
                    aspiration_speed=40,
                    move_speed=25,
                    dispense_speed=40,
                    volume=2)
            ]
        ),
        Async(
            pid="backbone-cleaning3",
            children=[
                Wait(time="65 seconds"),
                CMove(
                    from_vessel=solvent,
                    to_vessel=waste,
                    aspiration_speed=40,
                    move_speed=25,
                    dispense_speed=40,
                    volume=2,
                )
            ]
        )
        ]

        return steps

    @property
    def requirements(self) -> Dict[str, Dict[str, Any]]:
        """Get any requirements this step needs

        Returns:
            Dict[str, Dict[str, Any]]: Dictionary containing step requirements
        """


        return {
            'vessel': {
                'sequence': self.sequence,
            }
        }
