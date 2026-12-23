from xdl.steps.templates.abstract_template import AbstractXDLElementTemplate
from xdl.steps import AbstractStep
from xdl.constants import VESSEL_PROP_TYPE

class AbstractRunColumnStep(AbstractXDLElementTemplate, AbstractStep):
    """Placeholder. Needs done properly in future.
    """
    MANDATORY_NAME = 'RunColumn'

    MANDATORY_PROP_TYPES = {
        'from_vessel': VESSEL_PROP_TYPE,
        'to_vessel': VESSEL_PROP_TYPE,
        'column': str,
    }
