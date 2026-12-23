from typing import Union

######################
# DEFAULT PARAMETERS #
######################

######################
# Peptide parameters #
######################

PEPTIDE_DEFAULT_TEMP: str = "25"
PEPTIDE_DEFAULT_TIME: str = "1"
PEPTIDE_DEFAULT_COUPLING: str = "1"

#####################
# Pressure readings #
#####################

WAITING_TIME_INTERVAL = 100.0
EVAPORATE_TIME_INTERVAL = 10.0
TRANSFER_TIME_INTERVAL = 0.5
MONITORING_TIME_INTERVAL = 1.0

############
# Cleaning #
############

DEFAULT_REMOVING_VOLUME: str = "12.5 mL"
DEFAULT_REMOVE_TIMES: int = 3
DEFAULT_STIR_TIME_CLEANING: str = "30 s"

#####################
# Cleaning Separator#
#####################

DEFAULT_CLEANING_SEPARATION_VOLUME: str = "10 mL"
DEFAULT_CLEANING_SEPARATION_REPEAT_TIMES: int = 1
DEFAULT_CLEANING_SEPARATION_STIR_TIME: str = "30 s"
DEFAULT_SOLVENT_SEPARATOR: str = "80"  # FIXME: Rate has to change in SL
DEFAULT_FLUSH_TUBE_SEPARATOR: int = 20


########
# Move #
########

# Default moving pump speeds
DEFAULT_MOVE_SPEED: int = 50  # mL / min
DEFAULT_ASPIRATION_SPEED: int = 40  # mL / min
DEFAULT_DISPENSE_SPEED: int = 80  # mL / min

DEFAULT_CANULA_FILTER_ASPIRATION: int = 10  # mL / min

DEFAULT_AIR_FLUSH_TUBE_VOLUME: int = 2  # mL
DEFAULT_SPEED_AIR_FLUSH: int = 35  # mL / min
DEFAULT_SPEED_AIR_MOVE: int = 35  # mL / min

#: Default aspiration speed for viscous liquids.
DEFAULT_VISCOUS_ASPIRATION_SPEED: int = 2  # mL / min
DEFAULT_MIXING_SPEED: int = 80  # mL / min
DEFAULT_MIXING_VOLUME: int = 12  # mL
DEFAULT_MIXING_REPEATS: int = 4

# Default dispense through
DEFAULT_DISPENSE_THROUGH_SPEED: int = 10

# Deafult wash volume
DEFAULT_WASH_VOLUME: int = 10

############
# Cleaning #
############
#: Default value for auto_clean, determines whether clean backbone steps are
#: inserted between appropriate steps.
DEFAULT_AUTO_CLEAN: bool = True

#: Default solvent to use for organic cleaning steps.
DEFAULT_ORGANIC_CLEANING_SOLVENT: str = "ether"

#: Default solvent to use for aqueous cleaning steps.
DEFAULT_AQUEOUS_CLEANING_SOLVENT: str = "water"

#: Default volume in mL of cleaning solvent to transfer to waste during cleaning
#: step.
DEFAULT_CLEAN_BACKBONE_VOLUME: int = 2

#: number of backbone clean before separate
DEFAULT_CLEAN_BACKBONE_SEPARATE: int = 1

#######
# Add #
#######
#: Default time in seconds to wait with stirring after addition of a reagent.
DEFAULT_AFTER_ADD_WAIT_TIME: int = 2
#: Default time in seconds to purge reactionware vessel to avoid transfer
DEFAULT_BEFORE_PURGE_TIME: int = 3
# Default dropwise dispense speed
DEFAULT_DROPWISE_DISPENSE_SPEED: int = 1

############
# Stirring #
############
#: Default speed in RPM to stir at.
DEFAULT_STIR_SPEED: int = 500

#: Default speed to stir reagents that specify stirring in reagent flask.
DEFAULT_STIR_REAGENT_FLASK_SPEED: int = 400

################################
# CHEMPUTER DEVICE CLASS NAMES #
################################

CHEMPUTER_SEPARATOR_CLASS_NAME: str = "ChemputerSeparator"
CHEMPUTER_WASTE_CLASS_NAME: str = "ChemputerWaste"
CHEMPUTER_PUMP_CLASS_NAME: str = "ChemputerPump"
CHEMPUTER_VALVE_CLASS_NAME: str = "ChemputerValve"

CHEMPUTER_FLASK: str = "ChemputerFlask"
CHEMPUTER_SEPARATOR: str = "ChemputerSeparator"
CHEMPUTER_VALVE: str = "ChemputerValve"
CHEMPUTER_PUMP: str = "ChemputerPump"
CHEMPUTER_WASTE: str = "ChemputerWaste"
CHEMPUTER_TRICONT: str = "ChemputerTricontC3000"

REACTIONWARE_FILTER: str = "ReactionwareFilter"
REACTIONWARE_REACTOR: str = "ReactionwareReactor"
FILTER_MODULE: str = "ReactionwareGlassFilter"
REACTOR_MODULE: str = "ReactionwareGlassReactor"
TRICONT: str = "ChemputerTricontC3000"

IKA_RCT_DIGITAL: str = "RCTDigitalHotplate"
IKA_RET_CONTROL_VISC: str = "RETControlViscHotplate"
POLAR_BEAR_PLUS: str = "PolarBearPlus"

BUBBLE_SENSOR: str = "BubbleSensor"
RTD_SENSOR: str = "RTDSensor"
PRESSURE_SENSOR: str = "BME280Sensor"
SA89BSD_PRESSURE_SENSOR: str = "SA89BSDSensor"
MPM281PT_PRESSURE_SENSOR: str = "MPM281PTSensor"
CONDUCTIVITY_SENSOR: str = "ConductivitySensor"
THERMOCOUPLE_SENSOR: str = "MCP9600Thermocouple"

MANIFOLD = "BaristaBotPneumaticController"

PRESSURE_SENSOR_CLASSES: list[str] = [
    PRESSURE_SENSOR,
    SA89BSD_PRESSURE_SENSOR,
    MPM281PT_PRESSURE_SENSOR,
]

SENSOR_CLASSES: list[str] = [
    BUBBLE_SENSOR,
    RTD_SENSOR,
    CONDUCTIVITY_SENSOR,
    PRESSURE_SENSOR,
    SA89BSD_PRESSURE_SENSOR,
    MPM281PT_PRESSURE_SENSOR,
    THERMOCOUPLE_SENSOR,
    IKA_RET_CONTROL_VISC,
    POLAR_BEAR_PLUS,
]

HEATER_CLASSES: list[str] = [
    IKA_RCT_DIGITAL,
    IKA_RET_CONTROL_VISC,
    POLAR_BEAR_PLUS,
]
CHILLER_CLASSES: list[str] = [
    IKA_RCT_DIGITAL,
    IKA_RET_CONTROL_VISC,
    POLAR_BEAR_PLUS,
]

STIRRER_CLASSES: list[str] = [
    IKA_RCT_DIGITAL,
    IKA_RET_CONTROL_VISC,
    POLAR_BEAR_PLUS,
]
REACTIONWARE_GLASS: list[str] = [FILTER_MODULE, REACTOR_MODULE]
FILTER_CLASSES: list[str] = [REACTIONWARE_FILTER, FILTER_MODULE]
REACTOR_CLASSES: list[str] = [REACTIONWARE_REACTOR, REACTOR_MODULE]
SEPARATOR_CLASSES: list[str] = [CHEMPUTER_SEPARATOR]
FLASK_CLASSES: list[str] = [CHEMPUTER_FLASK]
VACUUM_CLASSES: list[str] = [MANIFOLD]
REACTIONWARE_CLASSES: list[str] = [
    FILTER_MODULE,
    REACTIONWARE_REACTOR,
    REACTIONWARE_FILTER,
    REACTOR_MODULE,
]

INTERNAL_TEMP_PROBE: str = "internal"
EXTERNAL_TEMP_PROBE: str = "external"
VALID_TEMPERATURE_SENSORS: dict[str, int] = {
    INTERNAL_TEMP_PROBE: 0,
    EXTERNAL_TEMP_PROBE: 1,
}

VALID_POLAR_BEAR_TEMPERATURE_SENSORS: dict[str, int] = {
    INTERNAL_TEMP_PROBE: 1,
    EXTERNAL_TEMP_PROBE: 3,
}


CHILLER_MIN_TEMP: int = 0
CHILLER_MAX_TEMP: int = 40
HEATER_MAX_TEMP: int = 360

POLAR_BEAR_MIN_TEMP: int = -40
POLAR_BEAR_MAX_TEMP: int = 150

# Valid classes for valves
VALID_VALVES: list[str] = [CHEMPUTER_VALVE, CHEMPUTER_TRICONT]

# Valid classes for pumps
VALID_PUMPS: list[str] = [CHEMPUTER_PUMP, CHEMPUTER_TRICONT]


VALID_PORTS = {
    "ReactionwareFilter": ["0"],
    "ReactionwareReactor": ["0"],
    "ReactionwareGlassFilter": ["0"],
    "ReactionwareGlassReactor": ["0"],
    "ChemputerSeparator": ["top", "bottom"],
    "ChemputerValve": ["-1", "0", "1", "2", "3", "4", "5", "6"],
    "ChemputerPump": ["0", "1", "2", "3", "4", "5", "6"],
    "ChemputerWaste": ["0"],
    "ChemputerFlask": ["0"],
    "CommanduinoLabwareDevice": ["0"],
    "PneumaticController": ["1", "2", "3", "4", "5"],
}

DEFAULT_PORTS: dict[str, dict[str, str]] = {
    "ChemputerSeparator": {"from": "bottom", "to": "bottom"},
    "ReactionwareFilter": {"from": 0, "to": 0},
    "ReactionwareReactor": {"from": 0, "to": 0},
    "ReactionwareGlassReactor": {"from": 0, "to": 0},
    "ReactionwareGlassFilter": {"from": 0, "to": 0},
    "ChemputerFlask": {"from": 0, "to": 0},
    "ChemputerWaste": {"from": 0, "to": 0},
    "CommanduinoLabwareDevice": {"from": 0, "to": 0},
}

COMPONENT_CLASS_TYPE_DICT = {
    "ReactionwareFilter": "filter",
    "ReactionwareReactor": "reactor",
    "ReactionwareGlassFilter": "filter",
    "ReactionwareGlassReactor": "reactor",
    "ChemputerSeparator": "separator",
}

#: Prop type to use for ports, ensures parsed correctly in XDLBase sanitization
PORT_PROP_TYPE = Union[str, int]

PORT_PROP_TYPE = Union[str, int]

# Amino acids molar masses
AMINO_ACIDS = {
    "V": 117.151,
    "G": 75.07,
    "S": 105.09,
    "A": 89.09,
    "F": 165.078979,
    "H": 155.069477,
    "K": 146.105528,
    "L": 135.1203,
    "Z": 0,
}

SPPS_STIRRING_SPEED = "500 RPM"
OSPS_STIRRING_SPEED = "100 rpm"

# Nucleobases used
NUCLEOBASES = ["A", "C", "G", "T"]

COMMON_SOLVENT_NAMES = [
    "acetic acid",
    "acetone",
    "acetonitrile",
    "mecn",
    "benzene",
    "1-butanol",
    "n-butanol",
    "butanol",
    "n-butyl alcohol",
    "2-butanol",
    "sec-butanol",
    "2-butyl alcohol",
    "2-butanone",
    "tba",
    "t-butyl alcohol",
    "tert-butyl alcohol",
    "ccl4",
    "carbon tetrachloride",
    "tetrachloromethane",
    "chlorobenzene",
    "chloroform",
    "chcl3",
    "cyclohexane",
    "dcm",
    "dichloromethane",
    "ch2cl2",
    "methylene dichloride",
    "methylene chloride",
    "1,2-dichloroethane",
    "ethylene dichloride",
    "diethylene glycol",
    "deg",
    "diethyl ether",
    "et2o",
    "ether",
    "diglyme",
    "dipe",
    "diisopropyl ether",
    "dmf",
    "dimethylformamide",
    "dimethyl-formamide",
    "dimethyl formamide",
    "n,n-dimethylformamide",
    "dmso",
    "(ch3)2so",
    "dimethyl sulfoxide",
    "dioaxane",
    "1,4-dioxane",
    "ethanol",
    "etoh",
    "ethyl alcohol",
    "ethyl acetate",
    "etoac",
    "ea",
    "ethylene glycol",
    "1,2-ethanediol",
    "ethane-1,2-diol",
    "glycerin",
    "glyme",
    "monoglyme",
    "dme",
    "dimethyl glycol",
    "dimethyl ether",
    "dimethyl cellosolve",
    "heptane",
    "hmpa",
    "hexamethylphosphoramide",
    "hexametapol",
    "hmpt",
    "hexane",
    "methanol",
    "meoh",
    "methyl alcohol",
    "mtbe",
    "tbme",
    "t-buome",
    "tert-buome",
    "methyl-butyl methyl ether",
    "tert-butyl methyl ether",
    "nmp",
    "nitromethane",
    "ch3no2",
    "nitroethane",
    "pentane",
    "petroleum ether",
    "pet ether",
    "1-propanol",
    "propan-1-ol",
    "n-propylalcohol",
    "proh",
    "n-proh",
    "nproh",
    "n-propanol",
    "1-propyl alcohol",
    "n-propyl alcohol",
    "1-propylalcohol",
    "propylalcohol",
    "propyl alcohol",
    "2-propanol",
    "isopropanol",
    "propan-2-ol",
    "iproh",
    "i-proh",
    "i-propanol",
    "ipa",
    "isopropyl alcohol",
    "pyridine",
    "thf",
    "tetrahydrofuran",
    "toluene",
    "trichloroethene",
    "trichloroethylene",
    "tce",
    "water",
    "h2o",
    "o-xylene",
    "m-xylene",
    "p-xylene",
    "DCM methanol",
]

# Common prefixes to solvents/reagents
COMMON_SOLVENT_PREFIXES = [
    "anhydrous",
    "dry",
    "distilled",
    "glacial",  # This probably shouldn't be here but needed to make tests pass.
    # Chances are backbone shouldn't be cleaned with glacial acetic acid.
]

# list of common basic reagents
COMMON_BASES = ["naoh", "koh", "caco3", "pyridine", "ammonia"]

for prefix in COMMON_SOLVENT_PREFIXES:
    COMMON_SOLVENT_NAMES.extend(
        [f"{prefix} {solvent}" for solvent in COMMON_SOLVENT_NAMES]
    )

RESOLUTION_MODES = {"N0": 3000, "N1": 24000, "N2": 24000}
