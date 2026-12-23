from typing import Any, Dict, Callable, List
from xdl.steps import AbstractBaseStep

class Callback(AbstractBaseStep):
    """Call ``fn`` when this step is executed with given args.

    Args:
        fn (Callable): Function to call. If the function has an output,
            the output will be returned by the Callback.
        args (List[Any]): arguments required by the function (fn).
        keyword_args (Dict[str, Any]): keyword arguments required by fn.
    """
    PROP_TYPES = {
        'fn': Callable,
        'args': List[Any],
        'keyword_args': Dict[str, Any]
    }

    def __init__(
        self,
        fn: Callable,
        args: List[Any] = [],
        keyword_args: Dict[str, Any] = {}
    ) -> None:
        super().__init__(locals())

    def execute(self, chempiler, logger, level=0):
        return self.fn(*self.args, **self.keyword_args)

    def locks(self, chempiler):
        return [], [], []
