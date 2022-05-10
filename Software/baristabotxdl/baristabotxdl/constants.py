from typing import Dict, List, Union

######################
# DEFAULT PARAMETERS #
######################

######################
# Peptide parameters #
######################

PEPTIDE_DEFAULT_TEMP: str = '25'
PEPTIDE_DEFAULT_TIME: str = '1'
PEPTIDE_DEFAULT_COUPLING: str = '1'

#####################
# Pressure readings #
#####################

WAITING_TIME_INTERVAL = 10
TRANSFER_TIME_INTERVAL = 1
MONITORING_TIME_INTERVAL = 1

########
# Move #
########

DEFAULT_AIR_FLUSH_TUBE_VOLUME = 5  # mL
DEFAULT_SPEED_AIR_FLUSH = 40 # mL / min
DEFAULT_SPEED_AIR_MOVE = 25 # mL / min

#: Default aspiration speed for viscous liquids.
DEFAULT_VISCOUS_ASPIRATION_SPEED = 2  # mL / min
DEFAULT_MIXING_SPEED = 80 # mL / min
DEFAULT_MIXING_VOLUME = 12 # mL
DEFAULT_MIXING_REPEATS = 4

############
# Cleaning #
############
#: Default value for auto_clean, determines whether clean backbone steps are
#: inserted between appropriate steps.
DEFAULT_AUTO_CLEAN: bool = True

#: Default solvent to use for organic cleaning steps.
DEFAULT_ORGANIC_CLEANING_SOLVENT: str = 'ether'

#: Default solvent to use for aqueous cleaning steps.
DEFAULT_AQUEOUS_CLEANING_SOLVENT: str = 'water'

#: Default volume in mL of cleaning solvent to transfer to waste during cleaning
#: step.
DEFAULT_CLEAN_BACKBONE_VOLUME: int = 3

#############
# WashSolid #
#############

DEFAULT_FILTER_ANTICLOGGING_ASPIRATION_SPEED: int = 2

#######
# Add #
#######
#: Default time in seconds to wait with stirring after addition of a reagent.
DEFAULT_AFTER_ADD_WAIT_TIME: int = 2

############
# Stirring #
############
#: Default speed in RPM to stir at.
DEFAULT_STIR_SPEED: int = 400

#: Default speed to stir reagents that specify stirring in reagent flask.
DEFAULT_STIR_REAGENT_FLASK_SPEED: int = 400

################################
# CHEMPUTER DEVICE CLASS NAMES #
################################

CHEMPUTER_REACTOR_CLASS_NAME: str = 'ChemputerReactor'
CHEMPUTER_SEPARATOR_CLASS_NAME: str = 'ChemputerSeparator'
CHEMPUTER_FILTER_CLASS_NAME: str = 'ChemputerFilter'
CHEMPUTER_FLASK_CLASS_NAME: str = 'ChemputerFlask'
CHEMPUTER_WASTE_CLASS_NAME: str = 'ChemputerWaste'
CHEMPUTER_VACUUM_CLASS_NAME: str = 'ChemputerVacuum'
CHEMPUTER_PUMP_CLASS_NAME: str = 'ChemputerPump'
CHEMPUTER_VALVE_CLASS_NAME: str = 'ChemputerValve'

CHEMPUTER_FILTER: str = 'ChemputerFilter'
CHEMPUTER_REACTOR: str = 'ChemputerReactor'
CHEMPUTER_CARTRIDGE: str = 'ChemputerCartridge'
CHEMPUTER_WASTE: str = 'ChemputerWaste'
CHEMPUTER_FLASK: str = 'ChemputerFlask'
CHEMPUTER_VACUUM: str = 'ChemputerVacuum'
CHEMPUTER_SEPARATOR: str = 'ChemputerSeparator'
CHEMPUTER_VALVE: str = 'ChemputerValve'
CHEMPUTER_PUMP: str = 'ChemputerPump'

REACTIONWARE: str = 'Reactionware'
TRICONT: str = "ChemputerTricontC3000"

IKA_RCT_DIGITAL_CLASS_NAME: str = 'IKARCTDigital'
IKA_RET_CONTROL_VISC: str = 'IKARETControlVisc'
IKA_RV_10 = "IKARV10"
CVC3000 = "CVC3000"
IKA_MICROSTAR_75 = "IKAmicrostar75"
RZR_2052 = "RZR_2052"
HEIDOLPH_TORQUE_100 = "HeiTORQUE_100"
MANIFOLD = "PneumaticController"


HEATER_CLASSES: List[str] = [IKA_RCT_DIGITAL_CLASS_NAME, IKA_RET_CONTROL_VISC]
CHILLER_CLASSES: List[str] = [MANIFOLD]

STIRRER_CLASSES: List[str] = [IKA_MICROSTAR_75, RZR_2052, HEIDOLPH_TORQUE_100, IKA_RCT_DIGITAL_CLASS_NAME]
FILTER_CLASSES: List[str] = [CHEMPUTER_FILTER, REACTIONWARE]
REACTOR_CLASSES: List[str] = [CHEMPUTER_REACTOR, REACTIONWARE] ##SMZ reactionware classes
SEPARATOR_CLASSES: List[str] = [CHEMPUTER_SEPARATOR]
FLASK_CLASSES: List[str] = [CHEMPUTER_FLASK]
VACUUM_CLASSES: List[str] = [MANIFOLD]

CHILLER_MIN_TEMP: int = 0
CHILLER_MAX_TEMP: int = 40
HEATER_MAX_TEMP: int = 360


VALID_PORTS = {
    'ChemputerReactor': ['0', '1', '2'],
    'ChemputerSeparator': ['top', 'bottom'],
    'ChemputerFilter': ['top', 'bottom'],
    'IKARV10': ['evaporate', 'collect'],
    'ChemputerValve': ['-1', '0', '1', '2', '3', '4', '5', '6'],
    'ChemputerPump': ['0','1', '2', '3', '4', '5', '6'],
    'ChemputerWaste': ['0'],
    'ChemputerFlask': ['0'],
    'ChemputerCartridge': ['in', 'out'],
    'ChemputerVacuum': ['0'],
    'CommanduinoLabwareDevice': ['0'],
    'PneumaticController':['1', '2', '3', '4', '5', '6','7','8']
}

DEFAULT_PORTS: Dict[str, Dict[str, str]] = {
    'ChemputerSeparator': {'from': 'bottom', 'to': 'bottom'},
    'ChemputerReactor': {'from': 0, 'to': 0},
    'ChemputerFilter': {'from': 'bottom', 'to': 'top'},
    'ChemputerPump': {'from': 0, 'to': 0},
    'IKARV10': {'from': 'evaporate', 'to': 'evaporate'},
    'ChemputerFlask': {'from': 0, 'to': 0},
    'ChemputerWaste': {'from': 0, 'to': 0},
    'CommanduinoLabwareDevice': {'from': 0, 'to': 0}
}

COMPONENT_CLASS_TYPE_DICT = {
    'ChemputerFilter': 'filter',
    'ChemputerReactor': 'reactor',
    'ChemputerSeparator': 'separator',
    'IKARV10': 'rotavap',
    'Reactionware': 'reactor'
}

#: Prop type to use for ports, ensures parsed correctly in XDLBase sanitization
PORT_PROP_TYPE = Union[str, int]

FILTER_DEAD_VOLUME_INERT_GAS_METHOD: str = 'inert_gas'
FILTER_DEAD_VOLUME_LIQUID_METHOD: str = 'solvent'

#: Time to wait during venting of vacuum to ambient pressure.
DEFAULT_VACUUM_VENT_WAIT_TIME: float = 60

#: Default time to wait for rotavap arm lift/descend.
DEFAULT_ROTAVAP_WAIT_FOR_ARM_TIME: int = 5

PORT_PROP_TYPE = Union[str, int]

# Amino acids molar masses
AMINO_ACIDS = {
    'V': 117.151,
    'G': 75.07,
    'S': 105.09,
    'A': 89.09,
    'F': 165.078979,
    'H': 155.069477,
    'K': 146.105528,
    'L': 135.1203,
    'Z': 0,
}

SPPS_STIRRING_SPEED = '200 rpm'
OSPS_STIRRING_SPEED = '100 rpm'

# Nucleobases used
NUCLEOBASES = [
    'A',
    'C',
    'G',
    'T'
]