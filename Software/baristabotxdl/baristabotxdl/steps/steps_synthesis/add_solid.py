import copy

from xdl.steps.templates import AbstractAddSolidStep

from ..base_step import ChemputerStep
from ..steps_base.general import CConfirm


class AddSolid(ChemputerStep, AbstractAddSolidStep):

    PROP_TYPES = copy.deepcopy(AbstractAddSolidStep.MANDATORY_PROP_TYPES)
    PROP_TYPES.update(
        {
            "confirm_solid": bool,
        }
    )
    DEFAULT_PROPS = copy.deepcopy(AbstractAddSolidStep.MANDATORY_DEFAULT_PROPS)
    DEFAULT_PROPS.update(
        {
            "confirm_solid": True,
        }
    )
    PROP_LIMITS = AbstractAddSolidStep.MANDATORY_PROP_LIMITS

    def __init__(
        # Mandatory
        self,
        vessel: str,
        reagent: str,
        mass: float,
        amount: str = "default",
        mol: float = "default",
        time: float = "default",
        portions: int = "default",
        stir: bool = "default",
        stir_speed: float = "default",
        confirm_solid: bool = "default",
        **kwargs,
    ):
        super().__init__(locals())

    def get_steps(self):
        if self.confirm_solid:
            return [CConfirm(f"Is {self.reagent} ({self.mass}  g) in {self.vessel}?")]
        return []
