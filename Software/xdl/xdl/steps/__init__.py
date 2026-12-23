from typing import List

from xdl.steps.core import (
    AbstractAsyncStep,
    AbstractBaseStep,
    AbstractDynamicStep,
    AbstractStep,
    Step,
    UnimplementedStep
)
from xdl.steps.special import (
    Async,
    Await,
    Callback,
    Loop,
    Repeat,
    Wait
)

# Steps that don't contain step.steps
NON_RECURSIVE_ABSTRACT_STEPS: List[type] = (
    AbstractBaseStep, AbstractDynamicStep, AbstractAsyncStep
)