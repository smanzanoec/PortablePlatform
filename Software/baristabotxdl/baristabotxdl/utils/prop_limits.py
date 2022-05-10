from xdl.utils.prop_limits import PropLimit

VALVE_PORT_PATTERN = r'(-1|0|2|3|4|5)'

# -1, 1, 2, 3, 4, 5
VALVE_PORT_PROP_LIMIT = PropLimit(
    VALVE_PORT_PATTERN,
    hint='Expecting int from -1 to 5, e.g. "-1", "5".',
    default='0',
)

PNEUMATIC_CONTROLLER_PORT_PROP_LIMIT = PropLimit(
    r'(|1|2|3|4|6|6|7|8)',
    hint='Expecting int from 1 to 8, e.g. "1", "8".',
    default='1',
)

# -1, 1, 2, 3, 4, 5, top, bottom, evaporate, collect, in, out
PORT_PROP_LIMIT = PropLimit(
    r'(' + VALVE_PORT_PATTERN + r'|top|bottom|evaporate|collect|in|out)',
    hint='Expecting valid port identifier.',
    default='0',
)

VESSEL_TYPE_PROP_LIMIT = PropLimit(
    r'(filter|reactor|separator|rotavap|flask)',
    hint='Expecting one of "filter", "reactor", "separator", "rotavap" or "flask".',
)

VESSEL_CLASS_PROP_LIMIT = PropLimit(
    r'(ChemputerFilter|ChemputerReactor|ChemputerPump|ChemputerValve|ChemputerSeparator|ChemputerFlask|ChemputerWaste|ChemputerVacuum|ChemputerCartridge|JULABOCF41|Huber|IKARCTDigital|IKARETControlVisc|IKARV10|CVC3000|IKAmicrostar75|RZR_2052|HeiTORQUE_100)',
    hint='Expecting valid Chemputer device class name.',
)

INT_0_255_PROP_LIMIT = PropLimit(
    r'^(2[0-5][0-5]|1[0-9][0-9]|[0-9]?[0-9])$',
    hint='Expecting int from 0-255, e.g. "128".',
    default='0',
)
