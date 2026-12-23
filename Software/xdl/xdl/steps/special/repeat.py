# Std
from typing import Dict, Tuple, Union, List, Optional
import logging
import copy

# Other
import termcolor
from itertools import cycle
from networkx import MultiDiGraph

from xdl.steps.logging import (
    start_executing_step_msg,
    finished_executing_step_msg
)
from xdl.steps.utils import pretty_props_table
from xdl.utils.tracer import update_tracer
from xdl.utils.logging import get_logger, log_duration
from xdl.constants import DONE, EMPTY_MATCH
from xdl.steps import (
    AbstractStep, AbstractBaseStep, Step, AbstractDynamicStep, AbstractAsyncStep
)
from xdl.steps.special.monitor import AbstractMonitorStep
from xdl.steps.special.mock_measure import MockMeasure
from xdl.errors import (
    XDLError,
    XDLReagentNotDeclaredError,
    XDLVesselNotDeclaredError
)
from xdl.hardware import Component
from xdl.reagents import Reagent
from xdl.utils.misc import SanityCheck

# Steps that don't contain step.steps
NON_RECURSIVE_ABSTRACT_STEPS: List[type] = (
    AbstractBaseStep, AbstractDynamicStep, AbstractAsyncStep
)

class Repeat(AbstractStep):
    """Repeat children of this step ``self.repeats`` times.

    Args:
        repeats (int): Number of times to repeat children.
        children (List[Step]): Child steps to repeat.
        loop_variables (Dict[str, Tuple[str, str]]): dictionary of variables
            to be matched to specific values during execution. Key is string of
            of variable to be matched, value is tuple of
            (Reagent or Component attribute, value to match to attribute).
        iterative (bool): if true, will iterate through matches for general
            variables and execute all children of Repeat with those variables.
    """

    PROP_TYPES = {
        'repeats': int,
        'children': Union[Step, List[Step]],
        'loop_variables': Dict,
    }

    DEFAULT_PROPS = {
        'repeats': None,
        'loop_variables': {},
    }

    INTERNAL_PROPS = [
        'loop_variables',
    ]

    def __init__(
        self,
        children: Union[Step, List[Step]],
        repeats: Optional[int] = 'default',
        loop_variables: Optional[Dict[str, Tuple[str, str]]] = 'default',
        **kwargs
    ) -> None:
        super().__init__(locals())
        if type(children) != list:
            self.children = [children]
        self.replacement_dict = None
        self.iterative = False
        self.prep_functions = []

    def sanity_checks(self, graph: MultiDiGraph) -> List[SanityCheck]:
        """Gets a list of Sanity checks to perform for the step

        Args:
            graph (MultiDiGraph): Chemputer graph to check

        Returns:
            List[SanityCheck]: List of checks to perform
        """

        uses_measure = any([
            isinstance(step, MockMeasure)
            or isinstance(step, AbstractMonitorStep)
            for step in self.children
        ])

        return [
            SanityCheck(
                condition=not(self.repeats and self.loop_variables),
                error_msg='Repeat step cannot have both repeats and general \
variables.'
            ),
            SanityCheck(
                condition=not(uses_measure and self.repeats),
                error_msg='Repeat step cannot have both repeats and a \
measurement.'
            ),
            SanityCheck(
                condition=not(uses_measure and self.loop_variables),
                error_msg='Repeat step cannot have both loop variables and a\
 measurement.'
            ),
        ]

    def execute(
        self,
        platform_controller,
        logger: logging.Logger = None,
        level: int = 0,
        async_steps: List[str] = [],
        step_indexes: List[int] = None,
        tracer: List[Dict] = None,
    ) -> bool:
        """
        Execute self with given platform controller object.

        Args:
            platform_controller (platform_controller): Initialised platform
                controller object.
            logger (logging.Logger): Logger to handle output step output.
            level (int): Level of recursion in step execution.
            async_steps  (List[str]): List of currently executing async steps.
                Used by any ``Await`` steps encountered.
            step_indexes (List[int]): Indexes into steps list and substeps
                lists.

        Returns:
            bool: ``True`` if execution should continue, ``False`` if execution
            should stop.
        """
        tracer = [] if tracer is None else tracer

        if logger is None:
            logger = get_logger()

        # Log step start timestamp
        log_duration(self, 'start')

        # This is necessary if a step is being executed outside the context of
        # a XDL object.
        if not step_indexes:
            step_indexes = [0]

        self_step_indexes = copy.copy(step_indexes)

        matched_variables = []
        self.zipped_matches = EMPTY_MATCH

        # resolve any loop_variables from current Reagents and Components
        for v, spec in self.loop_variables.items():
            prop, val = spec
            matches = []

            if val.lower() == 'true':
                val = True
            elif val.lower() == 'false':
                val = False

            if val in ['Hardware', 'Reagent']:
                if prop == 'kind':
                    if val == 'Hardware':
                        matches = [
                            r.id for r in self.context.hardware
                        ]
                        logger.info(f"All hardware matched during iterative \
repeat for variable {v}")

                    elif val == 'Reagent':
                        matches = [r.name for r in self.context.reagents]
                        logger.info(f"All reagents matched during iterative \
repeat for variable {v}")

                    else:
                        raise XDLError(f"{val} was used as a loop variable \
alongside 'kind', only 'Hardware' or 'Reagent' can be used alongside kind to \
iterate over all Hardware or Reagent objects respectively.")
                else:
                    raise XDLError(f"{val} was used as a loop variable \
alongside 'Hardware' or 'Reagent'. 'kind' must be used to iterate over all \
Hardware or Reagent objects respectively.")

            elif prop in Reagent.PROP_TYPES:

                # match blueprint reagents from original Reagent properties
                # (those present in blueprint)
                if self.blueprint_spawned:
                    matches = [r.name for r in self.context.reagents if (
                        r.properties.get('original_properties')) and (
                        r.properties['original_properties'][prop] == val
                    )]
                else:
                    matches = [r.name for r in self.context.reagents if (
                        r.properties[prop] == val
                    )]

            elif prop in {*Component.PROP_TYPES, 'type'}:

                # match blueprint components from original Component properties
                # (those present in blueprint)
                if self.blueprint_spawned:
                    matches = [r.id for r in self.context.hardware if (
                        r.properties.get('original_properties')) and (
                        r.properties['original_properties'][prop] == val
                    )]
                else:
                    if prop == 'type':
                        prop = 'component_type'
                    matches = [c.id for c in self.context.hardware if (
                        c.properties[prop] == val
                    )]

            if matches:
                matched_variables.append([(v, m) for m in matches])

            # if no matches for loop variables, don't execute any child steps
            elif not matches and self.loop_variables:
                formatted_gv = [f"{g} ({s[0]} = {s[1]})" for g, s in (
                    self.loop_variables.items()
                )]
                logger.warning(
                    f"No matches for loop variables: {formatted_gv}"
                )
                return True

        if matched_variables:
            self.zipped_matches = list(zip(*matched_variables))
            self.repeats = 1
            self.iterative = True

        # If step is at recursion level 0 logging must be done here as it won't
        # be done inside the for loop below.
        if level == 0:
            logger.info(
                start_executing_step_msg(
                    self, step_indexes=step_indexes))

        # Bump recursion level
        level += 1

        # Add a placeholder for the next index so that it can be assigned to
        # using `step_indexes[level]`
        step_indexes.append(0)

        steps = self.steps
        if self.repeats is None:
            steps = cycle(steps)

        if not self.replacement_dict:
            self.replacement_dict = self.generate_variable_replacement_dict(
                steps=self.steps
            )

        for real_matches in self.zipped_matches:

            self.variables_to_match = {v[0]: v[1] for v in real_matches}

            if self.iterative:

                # replace general step properties with 'real' properties
                for step_tuples, r_props in self.replacement_dict.items():

                    to_replace = self.steps

                    for depth in range(len(step_tuples) - 1):
                        to_replace = to_replace[step_tuples[depth]].steps

                    s_to_resolve = to_replace[step_tuples[-1]]

                    for p, v in r_props.items():
                        s_to_resolve.properties[p] = self.variables_to_match[v]

            monitorings = []
            for i, step in enumerate(steps):

                self.original_step_properties = step.properties.copy()

                # replace equiv reference with loop variable if required
                if self.iterative:
                    s_equiv_r = step.context.equiv_reference
                    if s_equiv_r in self.variables_to_match:
                        step.context.update(
                            equiv_reference=self.variables_to_match[s_equiv_r],
                            reagents=[
                                *step.context.reagents, *self.context.reagents
                            ]
                        )

                if self.context and step.context:
                    step.context.update(reagents=self.context.reagents)
                for prep_function in self.prep_functions:
                    step.register_prep_function(
                        prep_function, platform_controller.graph
                    )
                    if not isinstance(step, Repeat):
                        step.final_sanity_check(graph=platform_controller.graph)

                # Update step indexes for current sub step
                step_indexes[level] = i
                step_indexes = step_indexes[:level + 1]

                # Log step execution
                logger.info(
                    start_executing_step_msg(
                        step, step_indexes=step_indexes))

                # Execute step
                try:
                    # Await async step finishing
                    if step.name == 'Await':
                        keep_going = step.execute(
                            async_steps,
                            logger=self.logger,
                            level=level,
                            step_indexes=step_indexes
                        )

                    # Execute normal step
                    else:
                        step_is_base_step = isinstance(step, AbstractBaseStep)

                        # Log base step start timestamp here, as it is easier
                        # than adding to all base step `execute` methods. Only
                        # base step logged here as normal step start / end
                        # timestamps logged at start / end of this method.
                        if step_is_base_step:
                            log_duration(step, 'start')

                        # Execute step, don't pass `step_indexes` to base step,
                        # and log step completion here. Step completion isn't
                        # needed to be logged for normal steps as it is done
                        # recursively at the end of this function.
                        if step_is_base_step:
                            # Execute step
                            update_tracer(tracer, step)
                            keep_going = step.execute(
                                platform_controller, self.logger, level=level)

                            # Log step completion
                            logger.info(
                                finished_executing_step_msg(step, step_indexes))
                        else:
                            update_tracer(tracer, step)
                            keep_going = step.execute(
                                platform_controller,
                                self.logger,
                                level=level,
                                step_indexes=step_indexes,
                                tracer=tracer
                            )

                        # Log base step  end timestamp here, as it is easier
                        # than adding to all base step `execute` methods.
                        if step_is_base_step:
                            log_duration(step, 'end')

                # It is disgusting to use except Exception, but the only reason
                # here is just to provide a bit of debug information if a step
                # crashes. Might want to remove this in future.
                except Exception as e:
                    step_failed_msg = termcolor.colored(
                        'Step failed', color='red', attrs=['bold'])
                    step_name = termcolor.colored(
                        step.name, color='cyan', attrs=['bold'])
                    props_table = termcolor.colored(
                        pretty_props_table(step.properties), color='cyan')
                    logger.exception(
                        f'{step_failed_msg} {step_name}\n'
                        f'{step.human_readable()}\n'
                        f'{props_table}'
                    )
                    raise e

                # reset set properties after execution
                if not isinstance(step, (AbstractMonitorStep, MockMeasure)):
                    step.properties = self.original_step_properties

                # If keep_going is False break execution. This is used by the
                # Confirm step to stop execution if the user doesn't wish to
                # continue.
                if keep_going is False:
                    return False

                if step.name in ["Monitor", "MockMeasure"]:
                    # Monitor steps return DONE, if condition was met
                    monitorings += [keep_going == DONE]

                is_end_of_cycle = (i + 1) % len(self.steps) == 0
                if is_end_of_cycle:
                    # Careful: `all([])` => `True`
                    if (monitorings and all(monitorings)):
                        break
                    monitorings = []

            # Log step end timestamp
            log_duration(self, 'end')
            logger.info(finished_executing_step_msg(self, self_step_indexes))

        # Return `keep_going` flag as `True`.
        return True

    def get_steps(self):
        steps = []
        if self.repeats is None:
            return self.children
        for _ in range(self.repeats):
            steps.extend(self.children)
        return steps

    def human_readable(self, language='en'):

        repeats = ""

        if self.repeats:
            repeats = f"{self.repeats} times"

        if self.loop_variables:
            formatted_gv = [
                f"{r[0]} = {r[1]}" for r in self.loop_variables.values()
            ]
            repeats = f"whilst iterating over {formatted_gv}"

        monitoring = any([isinstance(
            s, (AbstractMonitorStep, MockMeasure)
        ) for s in self.steps])

        if monitoring:
            repeats = repeats + " until done"

        human_readable = f'Repeat {repeats}:\n'
        for step in self.children:
            human_readable += f'    {step.human_readable()}\n'
        return human_readable

    def _validate_vessel_and_reagent_props_step(
        self, step, reagent_ids, vessel_ids
    ):
        """Validate that all vessels and reagents used in Repeat are
        declared in corresponding sections of XDL.

        Args:
            step (Step): Step to validate all vessels and reagents declared.
            reagent_ids (List[str]): List of all declared reagent ids.
            vessel_ids (List[str]): List of all declared vessel ids.

        Raises:
            XDLReagentNotDeclaredError: If reagent used in step but not declared
            XDLVesselNotDeclaredError: If vessel used in step but not declared
        """

        if step.loop_variables:
            reagent_ids = [*reagent_ids, *list(step.loop_variables.keys())]
            vessel_ids = [*vessel_ids, *list(step.loop_variables.keys())]

        for prop, prop_type in step.PROP_TYPES.items():

            # Check vessel has been declared
            if prop_type == 'vessel':
                vessel = step.properties[prop]
                if vessel and vessel not in vessel_ids:
                    raise XDLVesselNotDeclaredError(vessel)

            # Check reagent has been declared
            elif prop_type == 'reagent':
                reagent = step.properties[prop]
                if reagent and reagent not in reagent_ids:
                    raise XDLReagentNotDeclaredError(reagent)

        # Check child steps, don't need to check substeps as they aren't
        # obligated to have all vessels used explicitly declared.
        if hasattr(step, 'children'):
            for substep in step.children:
                substep._validate_vessel_and_reagent_props_step(
                    step=substep,
                    reagent_ids=reagent_ids,
                    vessel_ids=vessel_ids
                )

    def final_sanity_check(self, graph: MultiDiGraph) -> None:
        """Run all ``SanityCheck`` objects returned by ``sanity_checks``. Can be
        extended if necessary but ``super().final_sanity_check()`` should always
        be called.
        """
        for sanity_check in self.sanity_checks(graph):
            sanity_check.run(self)

    def register_prep_function(self, function, graph):
        """
        Registration of function to be called to prepare the step for execution.

        if loop_variables (variables that need to be resolved just before
        execution), store the function until execution.
        """
        self.prep_functions.append(function)

        # If no loop variables, prepare children steps for
        # execution as normal
        if not self.loop_variables:
            [function(
                graph=graph, step=step
            ) for step in self.steps if not hasattr(step, 'loop_variables')]

    def generate_variable_replacement_dict(
        self,
        steps: List[Step],
        index_string: str = None
    ):
        """
        Iterates through all levels of steps recursively and records any step
        properties that are present in self.loop_variables by step index.
        These are variables which will need to be replaced before execution.

        Args:
            step (List[Step]): List of Steps to search through.
            index_string: prefix string of step index. Must be convertable
                to a tuple.

        Returns dict_to_return (Dict[tuple, any]): Dictionary of all step and
            substep indices, with a dictionary value containing any properties
            whos values are in self.loop_variables.
        """

        dict_to_return = {}

        for k, substep in enumerate(steps):

            if index_string is None:
                index_string = ()

            local_index_string_deep = (*index_string, k, )

            if hasattr(substep, 'children'):
                dict_of_substeps = self.generate_variable_replacement_dict(
                    steps=substep.steps,
                    index_string=local_index_string_deep
                )
                dict_to_return.update(dict_of_substeps)

            else:
                # record step properties and value if value is in
                # self.loop_variables.
                dict_to_return[local_index_string_deep] = {
                    prop: val for prop, val in substep.properties.items()
                    if type(val) == str and val in self.loop_variables
                }

        return dict_to_return

    def reagents_consumed(self, graph: MultiDiGraph) -> Dict[str, float]:
        """
        Return dictionary of reagents and volumes consumed in mL like this:
        ``{ reagent: volume... }`` if reagent is present in Reagents section
        of XDL (retrieved via context).

        Will not return reagents consumed of iterative / general reagents.

        Args:
            graph (MultiDiGraph): Graph to use when calculating volumes of
                reagents consumed by step.

        Returns:
            Dict[str, float]: Dict of reagents volumes consumed by step in
            format ``{reagent_id: reagent_volume...}``.
        """
        reagents_consumed = {}

        for step in self.steps:

            try:
                consumed = step.reagents_consumed(graph=graph)

            # for reagents that are determined during execution
            # (loop_variable)
            except (KeyError, TypeError):
                consumed = {}

            for reagent, volume in consumed.items():

                if self.loop_variables:
                    if reagent in [r.name for r in self.context.reagents]:
                        if reagent in reagents_consumed:
                            reagents_consumed[reagent] += volume
                        else:
                            reagents_consumed[reagent] = volume

                else:
                    if reagent in reagents_consumed:
                        reagents_consumed[reagent] += volume
                    else:
                        reagents_consumed[reagent] = volume

        return reagents_consumed
