#  std
import copy
from typing import Dict, List, Union, Tuple, Any, Optional

#  relative
from xdl.steps.core.step import Step
from xdl.context import Context
from xdl.platforms import AbstractPlatform
from xdl.reagents import Reagent
from xdl.hardware import Hardware, Component
from xdl.parameters import Parameter
from xdl.variables import Variable
from xdl.errors import (
    XDLMismatchedBlueprintID,
    XDLInvalidBlueprintMappingID,
    XDLNoParameterValue,
    XDLError
)

class Blueprint():
    def __init__(
        self,
        id: str,
        props: Dict[str, Any],
        steps: Dict[str, Union[List[Step], Tuple[str, Dict[str, Any]]]],
        hardware: List[Tuple[str, Dict[str, Any]]],
        reagents: List[Tuple[str, Dict[str, Any]]],
        parameters: List[Tuple[str, Dict[str, Any]]],
        platform: 'AbstractPlatform',
        context: Context,
        _xdl_reagents: Optional[List[Reagent]] = None,
        _xdl_hardware: Optional[Hardware] = None,
        _xdl_variables: Optional[List[Variable]] = None,
        _xdl_parameters: Optional[List[Parameter]] = None,
        _equiv_reference: Optional[str] = None,
        _equiv_amount: Optional[str] = None,
        **kwargs
    ):
        """XDL Blueprint: used to hold blueprint step template. Final steps
        can be instantiated for a given XDL synthesis by calling the
        ``spawn_steps_from_bp_step`` method.

        Args:
            id (str): Blueprint id.
            steps (Dict[str, Union[List[Step], Tuple[str, Dict[str, Any]]]]):
                Uninstantiated blueprint step templates.
            hardware (List[Tuple[str, Dict[str, Any]]]): Map of component ids
                to component props. Used for mapping to Component objects during
                XDL syntheses.
            reagents (List[Tuple[str, Dict[str, Any]]]): [description]
            context (Context): [description]
            platform (AbstractPlatform): [description]

            XDL attrs:
            These are updated on every call of ``spawn_steps_from_bp_step``
            _xdl_reagents (Optional[List[Reagent]], optional): Reagent objects
                in XDL object. Defaults to None.
            _xdl_hardware (Optional[Hardware], optional): list of Component
                objects in XDL object. Defaults to None.
            _xdl_variables (Optional[List[Variable]], optional): list of
                variables in XDL object. Defaults to None.
            _xdl_parameters (Optional[List[Parameter]], optional): list of
                Parameter objects in XDL object. Defaults to None.
            _equiv_reference (str, optional): reagent to act as a reference
                when calculating equivalents. Defaults to None.
            _equiv_amount (str, optional): amount of reference reagent equal to
                one equivalent (including units) e.g "2.0 g".
                Valid units include mol, g, mL. Defaults to None.
        """
        self.id = id
        self.steps = steps
        self.props = props
        self.hardware = hardware
        self.reagents = reagents
        self.internal_parameters = parameters
        self.platform = platform
        self._step_lib = platform.step_library
        self._xdl_reagents = _xdl_reagents
        self._xdl_hardware = _xdl_hardware
        self._xdl_variables = _xdl_variables
        self._xdl_parameters = _xdl_parameters
        self._xdl_bp_step = None
        self.equiv_reference = _equiv_reference
        self.equiv_amount = _equiv_amount

        self.init_context(context=context, **kwargs)

    def steps_from_bp_step(
        self,
        bp_steps: List[Step]
    ) -> List[Step]:
        """Takes a list of blueprint step tuples and returns list of final,
        instantiated Step objects.

        Args:
            bp_steps (List[Tuple[str, Dict]]): list of Blueprint step
                templates.
        Returns:
            List[Step]: list of instantiated steps.
        """
        steps = []

        #  iterate through BP step tuples, retrieving step type from step
        #  library and parsing final step props
        for step in bp_steps:
            if step.name in self._step_lib:
                step_type = self._step_lib[step.name]

                #  final props for step instantiation - ensure step has proper
                #  validation of props by flagging as full, non-blueprint
                #  step
                final_props = {
                    'blueprint': False,
                    'blueprint_spawned': True,
                    'context': Context(parent_context=self.context)}

                for prop, bp_value in step.init_props.items():

                    if prop == 'loop_variables':
                        final_props[prop] = bp_value
                        continue

                    if prop == 'equiv_reference':
                        if bp_value in self.mapped_reagents:
                            bp_value = self.mapped_reagents[bp_value].name

                    #  populate child steps
                    if prop == 'children':

                        #  pass on loop variables to children to exclude them
                        #  from step reagent / vessel validation
                        for child in bp_value:
                            p_loop = step.init_props.get('loop_variables')
                            if p_loop and not child.init_props.get(
                                'loop_variables'
                            ):
                                child.init_props['loop_variables'] = p_loop
                        final_props[prop] = self.steps_from_bp_step(bp_value)
                        continue

                    #  parse parameter prop
                    if prop.startswith('param.') or (
                        bp_value in self.mapped_parameters
                    ):

                        if prop.startswith('param.'):
                            prop = prop.split('.')[-1]
                            original_value = bp_value
                        bp_value = self.mapped_parameters[bp_value].value

                        if not bp_value:
                            raise XDLNoParameterValue(
                                parameter_id=original_value
                            )

                    #  map reagents and components to correct ids
                    if bp_value in self.mapped_reagents:
                        final_props[prop] = self.mapped_reagents[bp_value].name
                    elif bp_value in self.mapped_components:
                        final_props[prop] = self.mapped_components[bp_value].id

                    else:
                        final_props[prop] = bp_value

                #  instantiate step
                step = step_type(**final_props)

                # validate vessel and reagent prop types for steps
                # whos properties cannot be resolved during execution
                if 'loop_variables' not in final_props:
                    reagent_ids = [
                        r.name for r in self.mapped_reagents.values()
                    ]
                    vessel_ids = [c.id for c in self.mapped_components.values()]
                    step._validate_vessel_and_reagent_props_step(
                        step=step,
                        reagent_ids=reagent_ids,
                        vessel_ids=vessel_ids
                    )

                steps.append(step)

            else:
                steps.extend(self.construct_bp_substep(step))
        return steps

    def construct_bp_substep(
        self,
        bp_step: Step
    ) -> List[Step]:
        """
        Instantiate final steps from blueprint substep. This is done
        recursively.

        Args:
            bp_step (Step): blueprint Step template.

        Returns:
            List[Step]: list of final, instantiated steps with correct and
                final props.
        """
        try:
            target_blueprint = copy.deepcopy(
                self.mapped_blueprints[bp_step.name]
            )
        # try to match substep from blueprint in working directory
        except KeyError:

            if hasattr(self.context, 'working_directory_bps'):
                wd_bps = self.context.working_directory_bps
                matches = [bp for bp in wd_bps if bp.id == bp_step.name]
                if matches:

                    # raise error if more than 1 matching blueprint is found
                    if len(matches) > 1:
                        raise XDLError(f'More than one blueprint found ({matches}) for \
                            {bp_step.name} in {self.context.working_directory}')
                    else:
                        target_blueprint = matches[0]

                # raise error if step cannot be resolved from blueprints
                else:
                    raise XDLError(f'{bp_step.name} is not a valid step type.')

            else:
                raise XDLError(
                    f'{bp_step.name} cannot be instantiated, \
    please check it is a valid step.')

        for prop, bp_value in bp_step.init_props.items():

            if prop == 'equiv_reference':
                if bp_value in self.mapped_reagents:
                    bp_value = self.mapped_reagents[bp_value].name
            elif bp_value in self.mapped_components:
                bp_value = self.mapped_components[bp_value].id
            elif bp_value in self.mapped_reagents:
                bp_value = self.mapped_reagents[bp_value].name
            elif bp_value in self.mapped_parameters:
                bp_value = self.mapped_parameters[bp_value].value
            bp_step.init_props[prop] = bp_value

        bp_equiv_reference = bp_step.init_props.get('equiv_reference')
        bp_equiv_amount = bp_step.init_props.get('equiv_amount')

        target_blueprint.context = target_blueprint.spawn_context(
            equiv_reference=bp_equiv_reference,
            equiv_amount=bp_equiv_amount
        )
        return target_blueprint.spawn_steps_from_bp_step(
            xdl_bp_step=bp_step,
            xdl_reagents=self._xdl_reagents,
            xdl_hardware=self._xdl_hardware,
            xdl_parameters=self._xdl_parameters,
            xdl_variables=self._xdl_variables
        )

    def spawn_context(
        self,
        equiv_reference: Optional[str] = None,
        equiv_amount: Optional[str] = None
    ) -> Context:
        """Generate specific context for blueprint steps.

        Args:
            equiv_reference (Optional[str], optional): name of equivalence
                reference reagent, if different from main synthesis ref
                reagent. Defaults to None.
            equiv_amount (Optional[str], optional): reference reagent amount,
                if different from main synthesis. Defaults to None.

        Returns:
            Context: copy of main context with blueprint-specific reference
                reagent and equiv amount.
        """
        context = copy.deepcopy(self.context)
        kwargs = {}

        if equiv_reference:
            if equiv_reference in self.mapped_reagents:
                equiv_reference = self.mapped_reagents[equiv_reference].name
            kwargs['equiv_reference'] = equiv_reference
        if equiv_amount:
            kwargs['equiv_amount'] = equiv_amount
        context.update(**kwargs)
        return context

    def spawn_steps_from_bp_step(
        self,
        xdl_bp_step: Step,
        xdl_reagents: List[Reagent] = None,
        xdl_hardware: Hardware = None,
        xdl_parameters: List[Parameter] = None,
        xdl_variables: List[Variable] = None,
        **kwargs
    ) -> List[Step]:
        """Instantiates Step objects from blueprint step template by mapping
        appropriate props.

        Args:
            xdl_bp_step (Tuple[str, Dict[str, Any]]): blueprint step template
                in format (`step.id` (str), `attrs` (Dict[str, Any])) where
                `step.id` == id for blueprint step template (must match) an id
                in `self.blueprints` and `attrs` == step props.
            xdl_reagents (List[Reagent], optional): list of XDL Reagent objects
                in target synthesis. Defaults to None.
            xdl_hardware (Hardware, optional): XDL Hardware object for target
                synthesis. Defaults to None.
            xdl_parameters (List[Parameter], optional): list of XDL Parameter
                objects for target synthesis. Defaults to None.
            xdl_variables (List[Variable], optional): list of XDL Variable
                objects for target synthesis. Defaults to None.

        Returns:
            List[Step]: list of instantiated steps.
        """
        self._xdl_bp_step = xdl_bp_step
        self._xdl_reagents = xdl_reagents
        self._xdl_hardware = xdl_hardware
        self._xdl_parameters = xdl_parameters
        self._xdl_variables = xdl_variables
        self._base_scale = self.context.base_scale

        if xdl_bp_step.name != self.id:
            raise XDLMismatchedBlueprintID(xdl_bp_step.name, self.id)
        return self.steps_from_bp_step(self.steps['no_section'])

    @property
    def mapped_blueprints(self) -> Optional[Dict[str, 'Blueprint']]:
        """
        Map of blueprint ids and corresponding Blueprint objects from the
        parent XDL object's context. This is required to enable recursive
        blueprints.

        Returns:
            Dict[str, Blueprint]: {
                bp.id: bp for bp in self.context.blueprints}
        """
        if hasattr(self, 'context'):
            if hasattr(self.context, 'blueprints'):
                return {bp.id: bp for bp in self.context.blueprints}
        return None

    @property
    def mapped_reagents(self) -> Dict[str, Reagent]:
        """Reagents mapped to blueprint bindings. NOTE: this will likely be
        updated once reagent bindings are implemented fully.

        Raises:
            XDLInvalidBlueprintMappingID: raised if one or more reagent ids in
                blueprint step do not map to any reagents defined for the
                blueprint.

        Returns:
            Dict[str, Reagent]: map of blueprint reagent aliases to XDL Reagent
                objects.
        """
        # instatiate default reagents
        mapped_reagents = {
            r[1]['name']: Reagent(**r[1])
            for r in self.reagents if 'name' in r[1]
        }
        default_ids = {m.id: m for m in mapped_reagents.values()}

        if not self._xdl_reagents:
            self._xdl_reagents = self.context.root_context.reagents

        # check default reagents are specified in XDL reagents
        if mapped_reagents and self._xdl_reagents:
            xdl_reagent_ids = [r.id for r in self._xdl_reagents]
            not_defined = [
                m for m in mapped_reagents if m not in xdl_reagent_ids
            ]
            if not_defined:
                raise XDLError(f'{not_defined} used as default reagents in \
blueprint "{self.id}" but not defined as Reagents in the main \
Synthesis section')

        reagent_ids = {r[0]: r[1] for r in self.reagents}

        if self._xdl_bp_step:
            for prop, value in self._xdl_bp_step.init_props.items():
                for xdl_reagent in self._xdl_reagents:
                    if value == xdl_reagent.name:
                        if prop not in reagent_ids:
                            if prop != 'equiv_reference':
                                raise XDLInvalidBlueprintMappingID(
                                    id=prop,
                                    valid_ids=reagent_ids,
                                    target_class='Reagent'
                                )
                        else:
                            # store original blueprint reagent properties
                            xdl_reagent.properties.update(
                                {'original_properties': reagent_ids[prop]}
                            )
                        # if default Reagent overwritten,
                        # keep original default name in mapped_reagents dict
                        if prop in default_ids:
                            mapped_reagents[
                                default_ids[prop].name
                            ] = xdl_reagent
                        else:
                            mapped_reagents[prop] = xdl_reagent

                # allow reagents that aren't in xdl reagents
                # for later resolution (using loop variables (LV))
                if prop in reagent_ids and not mapped_reagents.get(prop):
                    mapped_reagents[prop] = Reagent(name=value)

        if mapped_reagents:
            self.context.update(reagents=[*mapped_reagents.values()])
        return mapped_reagents

    @property
    def mapped_components(self) -> Dict[str, Component]:
        """Components mapped to blueprint bindings. NOTE: this will likely be
        updated once general bindings for hardware are implemented fully.

        Raises:
            XDLInvalidBlueprintMappingID: raised if one or more component ids in
                blueprint step do not map to any components defined for the
                blueprint.

        Returns:
            Dict[str, Component]: map of blueprint component aliases to XDL
                Component objects.
        """
        mapped_components = {}
        component_ids = {c[0]: c[1] for c in self.hardware}

        if not self._xdl_hardware:
            self._xdl_hardware = getattr(self.context, 'hardware')
            if not self._xdl_hardware:
                return None

        if self._xdl_bp_step:
            for prop, value in self._xdl_bp_step.init_props.items():
                for xdl_component in self._xdl_hardware.components:
                    if value == xdl_component.id:
                        if prop not in component_ids:
                            raise XDLInvalidBlueprintMappingID(
                                id=prop,
                                valid_ids=component_ids,
                                target_class='Component'
                            )
                        else:
                            # store original blueprint component properties
                            xdl_component.properties.update(
                                {'original_properties': component_ids[prop]}
                            )
                        mapped_components[prop] = xdl_component

                # allow components that aren't in xdl components
                # for later resolution (using loop variables (LV))
                if prop in component_ids and not mapped_components.get(prop):
                    mapped_components[prop] = Component(
                        id=value, component_type=''
                    )

        if mapped_components:
            self.context.update(hardware=[*mapped_components.values()])
        return mapped_components

    def instantiate_parameters(self) -> List[Parameter]:
        """Instantiates final Parameter objects from blueprint parameters.

        Returns:
            List[Parameter]: list of Parameter objects.
        """
        return [Parameter(**param[1]) for param in self.internal_parameters]

    @property
    def mapped_parameters(self) -> Dict[str, Parameter]:
        """Parameter objects mapped to parameter ids.

        Order of resolution is as follows:

        1.  map internal blueprint parameters from values provided in
            the init props when the blueprint is declared in the main synthesis
            section.

            a. first map any "global" parameters from init props
                (value matches id of parameter in synthesis section)

            b. then set parameter values to those provided in blueprint
                declaration (internal blueprint value mapping).

        2. if 1. is not possible, map the parameters from default values
            (value specified in parameter section)

        Returns:
            Dict[str, Parameter]: map of parameter ids to Parameter objects.
        """
        #  fetch internal (blueprint-specific) parameters
        parameters = self.instantiate_parameters()

        # try to map blueprint values using init props first
        if self._xdl_bp_step:

            for prop, value in self._xdl_bp_step.init_props.items():

                #  check if prop should map to a parameter
                if prop in [p.id for p in parameters]:

                    #  retrieve internal parameter
                    internal_parameter = [
                        p for p in parameters if p.id == prop
                    ][0]
                    internal_parameter.value = value

        # if no value in init, parameter.value will be used
        return {param.id: param for param in parameters}

    def init_context(self, context: Context, **kwargs) -> Context:
        """Sets context.

        Args:
            context (Context): Context container object.
        """
        kwargs = {
            **kwargs,
            **{
                'equiv_reference': self.equiv_reference,
                'equiv_amount': self.equiv_amount
            }
        }
        self.context = Context(**kwargs, parent_context=context)

    def update_context(self, **kwargs):
        """Updates context for any blueprint-specific attributes, and also
        XDL reagents, equivalence reference and equivalence amount.
        """
        if self._xdl_reagents:
            kwargs = {
                **kwargs,
                **{
                    'equiv_reference': self.equiv_reference,
                    'equiv_amount': self.equiv_amount,
                    'base_scale': self._base_scale
                }
            }
        self.context.update(**kwargs)
