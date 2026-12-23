from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from copy import copy
from typing import Dict, List, Any, Tuple, Union, Optional

from xdl.readwrite.validation import check_attrs_are_valid
from xdl.readwrite.utils import read_file
from xdl.context import Context
from xdl.constants import (
    SYNTHESIS_ATTRS,
    STEP_SECTIONS
)
from xdl.errors import XDLAttrDuplicateID, XDLDuplicateParameterID, XDLError
from xdl.steps import Step, AbstractBaseStep, Repeat
from xdl.blueprints import Blueprint
from xdl.reagents import Reagent
from xdl.hardware import Component
from xdl.parameters import Parameter
from xdl.variables import Variable
from xdl.metadata import Metadata

# For type annotations
if False:
    from xdl.platforms import AbstractPlatform

def apply_step_record(step: Step, step_record_step: Tuple[str, Dict]):
    assert step.name == step_record_step[0]
    for prop in step.properties:

        # Comments or context don't need to be applied to step record.
        # No point adding comment or context to substep in xdlexe.
        if prop in ['comment', 'context']:
            continue

        if prop != 'children' and prop != 'uuid':
            if prop not in step_record_step[1]:
                raise XDLError(f"Property {prop} missing from\
Step {step_record_step[0]}\nThis file was most likely generated from an\
older version of XDL. Regenerate the XDLEXE file using the latest\
version of XDL.")
            step.properties[prop] = step_record_step[1][prop]
    step.update()
    if not isinstance(step, AbstractBaseStep):
        try:
            assert len(step.steps) == len(step_record_step[2])
        except AssertionError:
            raise AssertionError(f'{step.steps}\n\n{step_record_step[2]}\
 {len(step.steps)} {len(step_record_step[2])}')
        for j, substep in enumerate(step.steps):
            apply_step_record(substep, step_record_step[2][j])

def synthesis_attrs_from_xdl(xdl_tree: ET.ElementTree) -> Dict[str, Any]:
    """Return attrs from ``<Synthesis>`` tag.

    Arguments:
        xdl_tree (ET.ElementTree): ElementTree constructed from XML string.

    Returns:
        Dict[str, Any]: Attr dict from ``<Synthesis>`` tag.
    """
    raw_attr = {}
    for element in xdl_tree.iter():
        raw_attr.update(element.attrib)
    processed_attr = {}
    for attr in SYNTHESIS_ATTRS:
        if attr['name'] in raw_attr:
            processed_attr[attr['name']] = raw_attr[attr['name']]
    return processed_attr

def metadata_from_xdl(xdl_tree: ET.ElementTree) -> Metadata:
    """Given XDL str return Metadata object.

    Arguments:
        xdl_tree (ET.ElementTree): ElementTree constructed from XML string.

    Returns:
        Hardware: Metadata object with any parameters included in XDL loaded
    """
    for element in xdl_tree.findall('*'):
        if element.tag == 'Metadata':
            return Metadata(**element.attrib)
    for element in xdl_tree.find('*'):
        if element.tag == 'Metadata':
            return Metadata(**element.attrib)
    return Metadata()

def steps_from_xdl(
    xdl_tree: ET.ElementTree,
    platform: 'AbstractPlatform',
    context: Context,
    blueprints: Optional[List[Blueprint]] = None,
    parameters: Optional[List[Parameter]] = None
) -> List[Step]:
    """Given standard, non-blueprint XDL ElementTree return list of
    Step objects.

    Arguments:
        xdl_tree (ET.ElementTree): ElementTree constructed from XML string.
        platform (AbstractPlatform): Platform to use when constructing step
            objects from XDL file.
        blueprints (List[Blueprint], optional): list of Blueprint objects
            used to instantiate XDL2 blueprint steps.
        parameters (List[Parameter], optional): list of Parameter objects
            from XDL file.

    Returns:
        List[Step]: List of Step objects corresponding to procedure described
        in ``xdl_str``.
    """

    if not blueprints:
        blueprints = getattr(context, 'blueprints')

    steps = {
        'no_section': [],
        'prep': [],
        'reaction': [],
        'workup': [],
        'purification': [],
    }
    step_record = None

    for element in xdl_tree.findall('*'):
        if element.tag == 'Procedure':
            step_record = get_full_step_record(element)
            for child in element.findall('*'):
                if child.tag in STEP_SECTIONS:
                    for step in child.findall('*'):
                        steps[child.tag.lower()].append(
                            xdl_to_step(
                                xdl_step_element=step,
                                step_type_dict=platform.step_library,
                                context=context,
                                platform=platform,
                                blueprints=blueprints,
                                parameters=parameters
                            )
                        )
                else:
                    steps['no_section'].append(
                        xdl_to_step(
                            xdl_step_element=child,
                            step_type_dict=platform.step_library,
                            context=context,
                            platform=platform,
                            blueprints=blueprints,
                            parameters=parameters
                        )
                    )
    return steps, step_record

def extract_tags(
    xdl_tree: ET.ElementTree, xpath: str, recursive=False
) -> Tuple[str, Dict]:
    """Parse XDL XML tree for a given XPath (part of the XML document).

    Args:
        xdl_tree (ET.ElementTree): ElementTree constructed from XML string.
        xpath (str): path to extract.
        recursive (bool, optional): If true, will look for 'children'
            within element and save them as an element attribute.
            Defaults to False.

    Returns:
        Tuple[str, Dict]: [description]
    """
    result = []
    for element in xdl_tree.findall(xpath):
        attrib = dict(element.attrib)
        if recursive:
            children = extract_tags(element, "*", recursive=True)
            if children:
                attrib["children"] = children
        # result.append((element.tag, attrib))
        result.append(element)
    return result

def blueprints_from_xdl(
    xdl_tree: ET.ElementTree,
    platform: 'AbstractPlatform',
    context: Context
) -> List[Blueprint]:
    #  iterate through elements in tree, parsing blueprints and steps
    elements = xdl_tree.iter()
    blueprints = []
    for element in elements:
        if element.tag == 'Blueprint':
            blueprints.append(
                xdl_to_blueprint(
                    xdl_blueprint_element=element,
                    platform=platform,
                    context=context
                )
            )
    return blueprints

def get_base_steps(step: ET.Element) -> List[AbstractBaseStep]:
    """Return all base steps from step XML tree, recursively.

    Args:
        step (ET.Element): Step XML tree to get base steps from.
    """
    base_steps = []
    children = step.findall('*')
    if children:
        for child in children:
            base_steps.extend(get_base_steps(child))
    else:
        return [step]
    return base_steps

def find_element(
    xml_obj: Union[ET.Element, ET.ElementTree],
    tag: str = 'Synthesis',
    recursive: bool = False
) -> Optional[ET.Element]:
    """Searches XML Element or ElementTree for child element with matching
    tag. Currently used to get `Synthesis` element from XDL2 XMLs.

    Args:
        xml_obj (Union[ET.Element, ET.ElementTree]): XML Element or
            ElementTree.
        tag (str, optional): tag to search for in xml_obj.
            Defaults to 'Synthesis'.
        recursive (bool, optional): True to search recursively through whole
            tree. False to look only at direct children. Defaults to False.
    Returns:
        Optional[ET.Element]: `Synthesis` Element if found in xml_obj;
            otherwise NoneType.
    """
    #  for recursive search, flag this in ElementPath
    if recursive:
        tag = f'.//{tag}'

    return xml_obj.find(tag)

def xdl_to_blueprint_step(
    element: ET.Element,
    step_type_dict: Dict[str, type],
    context: Context
) -> Step:
    """
    Generate a blueprint Step template from XML blueprint step element.

    Args:
        element (ET.Element): XML Element.

    Returns:
        Step: Step object. This will later be replaced with fully instantiated,
            final step(s) upon compilation.
    """
    children = [
        xdl_to_blueprint_step(
            element=child,
            step_type_dict=step_type_dict,
            context=context) for child in element.findall("*")
    ]
    attrib = dict(element.attrib)
    if children:
        attrib["children"] = children

    if element.tag in step_type_dict:

        step_type = step_type_dict[element.tag]

        attrib_copy = copy(attrib)

        for attr in attrib_copy:

            # resolve any Repeat arguments for general reagent or hardware
            if '.' in attr and issubclass(step_type, Repeat):
                arg, spec = attr.split('.')

                if spec in {
                    **Reagent.PROP_TYPES,
                    **Component.PROP_TYPES,
                    'type': str,
                    'kind': str
                }:

                    if 'loop_variables' not in attrib:
                        attrib['loop_variables'] = {
                            arg: (spec, attrib[attr])
                        }

                    else:
                        attrib['loop_variables'][arg] = (spec, attrib[attr])

                    attrib.pop(attr)

        check_attrs_are_valid(
            {k: v for k, v in attrib.items() if not k.startswith('param.')},
            step_type
        )

    return Step(
        param_dict={
            **{
                'blueprint': True,
                'blueprint_id': element.tag,
                'blueprint_step': True
            },
            **attrib
        },
        context=Context(parent_context=context)
    )

def xdl_to_blueprint(
    xdl_blueprint_element: ET.Element,
    platform: 'AbstractPlatform',
    context: Context
) -> Blueprint:
    """Given XDL blueprint element return corresponding Blueprint object.

    Arguments:
        xdl_blueprint_element (ET.Element): XDL step lxml element.

    Args:
        xdl_blueprint_element (ET.Element): [description]

    Returns:
        Blueprint: Blueprint object for spawning steps as required.
    """
    element_attrs = xdl_blueprint_element.attrib
    blueprint_dict = {
        'steps': {
            **{section: [] for section in STEP_SECTIONS},
            **{'no_section': []}
        },
        'hardware': [],
        'reagents': [],
        'parameters': [],
        'id': element_attrs['id'],
        'props': element_attrs,
        'base_scale': None
    }

    for child in xdl_blueprint_element.findall('*'):
        if child.tag in ['Hardware', 'Parameters']:
            for grandchild in child.findall('*'):
                blueprint_dict[child.tag.lower()].append(
                    (grandchild.attrib['id'], dict(grandchild.attrib))
                )
        elif child.tag == 'Reagents':
            for grandchild in child.findall('*'):
                if 'id' in grandchild.attrib:
                    blueprint_dict[child.tag.lower()].append(
                        (grandchild.attrib['id'], dict(grandchild.attrib))
                    )
                elif 'name' in grandchild.attrib:
                    blueprint_dict[child.tag.lower()].append(
                        (grandchild.attrib['name'], dict(grandchild.attrib))
                    )

        elif child.tag == 'Procedure':

            if 'base_scale' in child.attrib:
                blueprint_dict['base_scale'] = child.attrib['base_scale']
            for grandchild in child.findall('*'):
                if grandchild.tag in STEP_SECTIONS:
                    step_section = blueprint_dict[
                        'steps'][grandchild.tag]
                    for great_grandchild in grandchild.findall('*'):
                        step_section.append(
                            xdl_to_blueprint_step(
                                element=great_grandchild,
                                step_type_dict=platform.step_library,
                                context=context)
                        )
                else:
                    step_section = blueprint_dict['steps']['no_section']
                    step_section.append(
                        xdl_to_blueprint_step(
                            element=grandchild,
                            step_type_dict=platform.step_library,
                            context=context
                        )
                    )
    return Blueprint(**blueprint_dict, context=context, platform=platform)

def xdl_to_step(
    xdl_step_element: ET.Element,
    step_type_dict: Dict[str, type],
    context: Context,
    platform: 'AbstractPlatform',
    blueprints: Optional[List[Blueprint]] = None,
    parameters: Optional[List[Parameter]] = None
) -> Step:
    """Given XDL step element return corresponding Step object.

    Arguments:
        xdl_step_element (ET.Element): XDL step lxml element.
        step_type_dict: Dict[str, type]: Dict of step names to step classes,
            e.g. ``{ 'Add': Add... }``
        context (Context): Context container class for bringing root XDL
            attributes (e.g. reagents, hardware) in scope within steps.
        blueprint (bool, False): specifies whether step can be instantiated as
            is, or if it is part of a blueprint XDL. Defaults to False.
        blueprints (List[Blueprint]): list of blueprints associated with the
            xdl file. Defaults to None.
        parameters (List[Parameter]): list of parameters associated with the
            xdl file. Defaults to None.
        platform (AbstractPlatform): Platform to use when constructing step
            objects from XDL file.

    Returns:
        Step: Step object corresponding to step in ``xdl_step_element``.
    """
    #  valid XML tags corresponding to a step can either be a standard step or
    #  a blueprint (from which standard steps can later be spawned)
    blueprint_ids = [bp.id for bp in blueprints] if blueprints else []
    valid_tags = blueprint_ids + [step_name for step_name in step_type_dict]

    if not blueprints:
        blueprints = []

    if not context.invalid_steps:
        context.update(invalid_steps=[])

    # Check if step name is valid and get step class.
    if xdl_step_element.tag not in valid_tags:
        context.invalid_steps.append(xdl_step_element.tag)

    child_element_tags = [e.tag for e in xdl_step_element.findall('*')]
    children_steps = []

    # Nested elements like Repeat have Steps and Children elements
    # instead of just raw steps
    if 'Steps' in child_element_tags and 'Children' in child_element_tags:
        for child_element in xdl_step_element.findall('*'):
            if child_element.tag == 'Children':
                for child_step in child_element.findall('*'):
                    children_steps.append(
                        xdl_to_step(
                            xdl_step_element=child_step,
                            step_type_dict=step_type_dict,
                            context=context,
                            platform=platform,
                            blueprints=blueprints,
                            parameters=parameters
                        )
                    )

    else:
        children = xdl_step_element.findall('*')
        for child in children:
            children_steps.append(
                xdl_to_step(
                    xdl_step_element=child,
                    step_type_dict=step_type_dict,
                    context=context,
                    platform=platform,
                    blueprints=blueprints,
                    parameters=parameters
                )
            )

    # Check all attributes are valid.
    attrs = dict(xdl_step_element.attrib)

    blueprint_step = False

    # treat invalid as blueprint steps (will be resolved after _load_xdl)
    if (xdl_step_element.tag in blueprint_ids) or (
        xdl_step_element.tag not in step_type_dict
    ):
        step_type = Step
        blueprint_step = True
        attrs['blueprint_id'] = xdl_step_element.tag

    else:
        step_type = step_type_dict[xdl_step_element.tag]

    attrs_copy = copy(attrs)
    parameter_ids = [p.id for p in parameters]

    for attr in attrs_copy:
        if attrs[attr].lower() == 'none':
            attrs[attr] = None

        # resolve any parameter values
        if attr.startswith('param.') or attrs[attr] in parameter_ids:

            value = attrs[attr]
            if attr.startswith('param.'):
                attrs.pop(attr)
                attr = attr.split('.')[-1]

            attrs[attr] = map_xdl_to_parameter(
                value=value,
                parameters=parameters
            )

        # resolve any Repeat arguments for general reagent or hardware
        elif '.' in attr and issubclass(step_type, Repeat):

            arg, spec = attr.split('.')

            if spec in {
                **Reagent.PROP_TYPES,
                **Component.PROP_TYPES,
                'type': str,
                'kind': str
            }:
                reagent_ids = [r.name for r in context.reagents]
                component_ids = [c.id for c in context.hardware]
                all_ids = [*reagent_ids, *parameter_ids, *component_ids]

                if arg in all_ids:
                    raise XDLAttrDuplicateID(arg, f'{arg} used as a general \
variable in Repeat but also found as an id in Reagents, Parameters or Hardware.\
 Loop variable')
                if 'loop_variables' not in attrs:
                    attrs['loop_variables'] = {arg: (spec, attrs[attr])}

                else:
                    attrs['loop_variables'][arg] = (spec, attrs[attr])

                attrs.pop(attr)

    attrs['blueprint_step'] = blueprint_step

    check_attrs_are_valid(attrs, step_type)

    attrs['context'] = context

    if (not issubclass(step_type, AbstractBaseStep)
            and 'children' in step_type.__init__.__annotations__):
        attrs['children'] = children_steps

    attrs['param_dict'] = {'blueprint_step': blueprint_step}

    # Try to instantiate step, any invalid values given will throw an error
    # here.
    step = step_type(**attrs)

    return step

def xdl_to_component(xdl_component_element: ET.Element) -> Component:
    """Given XDL component element return corresponding Component object.

    Arguments:
       xdl_component_element (ET.Element): XDL component lxml element.

    Returns:
        Component: Component object corresponding to component in
        ``xdl_component_element``.
    """
    attrs = dict(xdl_component_element.attrib)

    # Check 'id' is in attrs..
    if 'id' not in attrs:
        raise XDLError(
            "'id' attribute not specified for component.")

    #  Check 'type' is in attrs.
    if 'type' not in attrs:
        raise XDLError(
            f"'type' attribute not specified for {attrs['id']} component.")
    check_attrs_are_valid(attrs, Component)

    # Rename 'type' attr to 'component_type' to avoid conflict with Python
    # built-in function type.
    attrs['component_type'] = attrs['type']
    del attrs['type']

    # Try to instantiate components, any invalid values given will throw an
    # error here.
    component = Component(**attrs)
    return component

def xdl_to_parameter(xdl_parameter_element: ET.Element) -> Parameter:
    """Given XDL parameter element return corresponding Parameter object.

    Arguments:
       xdl_parameter_element (ET.Element): XDL component lxml element.

    Returns:
        Parameter: Parameter object corresponding to parameter in
        ``xdl_parameter_element``.
    """
    attrs = dict(xdl_parameter_element.attrib)
    # Check 'id' is in attrs..
    if 'id' not in attrs:
        raise XDLError(
            "'id' attribute not specified for parameter.")

    check_attrs_are_valid(attrs, Parameter)

    # Rename 'type' attr to 'parameter_type' to avoid conflict with Python
    # built-in function type.
    attrs['parameter_type'] = attrs['type']
    del attrs['type']

    # Try to instantiate components, any invalid values given will throw an
    # error here.
    parameter = Parameter(**attrs)
    return parameter

def xdl_to_variable(
    xdl_variable_element: ET.Element, platform: 'AbstractPlatform'
) -> Variable:
    """Given XDL variable element return corresponding Variable object.

    Arguments:
       xdl_variable_element (ET.Element): XDL component lxml element.

    Returns:
        Variable: Variable object corresponding to variable in
        ``xdl_variable_element``.
    """
    attrs = dict(xdl_variable_element.attrib)

    vars_dict = platform.variable_library
    step_type = vars_dict[xdl_variable_element.tag]

    return step_type(**attrs)

def xdl_to_reagent(xdl_reagent_element: ET.Element) -> Reagent:
    """Given XDL reagent element return corresponding Reagent object.

    Arguments:
        xdl_reagent_element (ET.Element): XDL reagent lxml element.

    Returns:
        Reagent: Reagent object corresponding to reagent in
        ``xdl_reagent_element``.
    """
    # Check attrs are valid for Reagent
    attrs = dict(xdl_reagent_element.attrib)
    # Try to instantiate Reagent object and return it.
    reagent = Reagent(**attrs)

    return reagent

def map_xdl_to_parameter(
    value: str,
    parameters: List[Parameter]
) -> Any:
    """
    Map a non-blueprint (global) parameter to a Parameter value.

    Args:
        value (str): string to be mapped to a Parameter (must match a parameter
        id to be matched).
        parameters (List[Parameter]): List of Parameter objects to map to.

    Returns:
        parameter.value (Any): final mapped parameter value
    """

    if not parameters:
        return None

    parameter_match = [
        p for p in parameters if p.id == value
    ]

    if not parameter_match:
        return None

    if len(parameter_match) > 1:
        XDLDuplicateParameterID(parameter=value, matches=parameter_match)

    parameter = parameter_match[0]

    return parameter.value

##########################
# .xdlexe interpretation #
##########################

def get_full_step_record(procedure_tree: ET.Element) -> List[Tuple]:
    """Get the full step record for the procedure section of a xdlexe file.
    The step record is a nested representation of all steps and properties.
    It is needed so that top level steps can be initialised, and then properties
    of lower level steps are applied afterwards directly to the lower level
    steps. This allows editing of the xdlexe.

    Args:
        procedure_tree (ET.Element): XML tree of procedure section of XDL.

    Returns:
        List[Tuple]: Returns step record in format
        ``[(step_name, step_properties, substeps)...]``
    """
    step_record = []
    for step in procedure_tree.findall('*'):
        step_record.append(get_single_step_record(step))
    return step_record

def get_single_step_record(
        step_element: ET.Element) -> Tuple[str, Dict, List]:
    """Get step record for a single step.

    Args:
        step_element (ET.Element): XML tree for single step.

    Returns:
        Tuple[str, Dict, List]: Step record in the form
        ``(step_name, step_properties, substeps)``
    """
    children = []
    child_element_tags = [
        element.tag for element in step_element.findall('*')]
    # Nested elements like Repeat have Steps and Children elements
    # instead of just raw steps
    if 'Steps' in child_element_tags and 'Children' in child_element_tags:
        for child_element in step_element.findall('*'):
            if child_element.tag == 'Steps':
                for step in child_element.findall('*'):
                    children.append(get_single_step_record(step))
                break
    else:
        for step in step_element.findall('*'):
            children.append(get_single_step_record(step))
    return (step_element.tag, step_element.attrib, children)

def return_bps_from_folder(
    folder: str,
    context: Context,
    platform: 'AbstractPlatform',
) -> List[Blueprint]:
    """
    Given a folder, this function searches that folder for any .xdl files.
    From those files, it collates any blueprints and returns a list of
    Blueprint objects.

    Args:
        folder (str): folder to search for blueprint-containing '.xdl' files.
        context (Context): Context container class for bringing root XDL
            attributes (e.g. reagents, hardware) in scope within steps.
        platform (AbstractPlatform): Platform to use when constructing step
            objects from XDL file.

    Returns:
        List[Blueprint]: list of blueprints associated with the xdl files
         in the folder.
    """

    xdl_files = [
        os.path.join(folder, f) for f in os.listdir(
            folder) if f.endswith('.xdl')]

    all_blueprints = []

    if xdl_files:

        for xdl_file in xdl_files:

            xdl_tree = ET.ElementTree(
                ET.fromstring(read_file(xdl_file))
            )
            all_blueprints.extend(blueprints_from_xdl(
                xdl_tree=xdl_tree,
                platform=platform,
                context=context))

        if all_blueprints:
            for blueprint in all_blueprints:
                blueprint.context.update(working_directory_bps=all_blueprints)

    return all_blueprints
