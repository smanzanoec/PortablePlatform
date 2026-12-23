"""This approach may seem hacky, but it is effective. In the `CMove`
step, it is critical that the duration is calculated using a `Chempiler`
object to ensure accuracy. However, the duration step only takes the
graph as an argument. Changing this would be unnecessary for other steps
or platforms and would complicate duration calculation.

To address this, we instantiate the Chempiler object within the duration
method. However, this is inefficient because Chempiler instantiation is
time-consuming, and the `CMove` method may be called multiple times when
calculating the duration for an entire procedure.

Thus, to make this approach feasible, we use a Chempiler singleton
object that `CMove` can access within the duration method. If the same
graph object is provided as in the previous request, the existing
Chempiler object will be returned. If a different graph object is
supplied, a new Chempiler object will be created and returned.
"""

from chempiler import Chempiler
from commanduinolabware import CommanduinoLabware
from networkx import MultiDiGraph

from ..utils.execution import get_chempiler

# Singleton instance and ID for the Chempiler object
CHEMPILER_SINGLETON = None
_CHEMPILER_SINGLETON_GRAPH_ID = None


def get_chempiler_singleton(graph: MultiDiGraph) -> Chempiler:
    """Get a `Chempiler` object instantiated with the provided `graph`.
    Using this function is generally more efficient than instantiating a
    `Chempiler` object directly. For a full description, refer to the
    module docstring.

    Args:
        graph (MultiDiGraph): Graph to instantiate the `Chempiler` object with.

    Returns:
        Chempiler: `Chempiler` object instantiated with `graph`.
    """
    global CHEMPILER_SINGLETON, _CHEMPILER_SINGLETON_GRAPH_ID

    graph_id = id(graph)

    # Return existing singleton if the same graph is used
    if graph_id == _CHEMPILER_SINGLETON_GRAPH_ID:
        return CHEMPILER_SINGLETON

    # Create a new singleton for a different graph
    try:
        CHEMPILER_SINGLETON = get_chempiler(graph, device_modules=[])
        _CHEMPILER_SINGLETON_GRAPH_ID = graph_id
    except KeyError:
        # HACK: Avoid AnalyticalLabware dependency unless necessary
        from AnalyticalLabware.devices import chemputer_devices as analyticallabware

        device_modules = [analyticallabware]
        CHEMPILER_SINGLETON = get_chempiler(graph, device_modules=device_modules)
        _CHEMPILER_SINGLETON_GRAPH_ID = graph_id

    # Reset the CommanduinoLabware singleton for reinitialization in the same script
    CommanduinoLabware.reset()
    return CHEMPILER_SINGLETON
