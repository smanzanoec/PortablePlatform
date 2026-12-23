from __future__ import annotations

import datetime
import json
import logging
import os
import re
import sys
import tabulate
from copy import copy
import xml.etree.ElementTree as ET
from typing import List, Dict, Any, Union, Optional

from xdl.constants import XDL_1_ROOT, XDL_2_ROOT, CORE_CONTEXT_ATTRS
from xdl.errors import (
    XDLError,
    XDLInvalidFileTypeError,
    XDLInvalidPlatformControllerError,
    XDLStepIndexError,
    XDLStepNotInStepsListError,
    XDLExecutionBeforeCompilationError,
    XDLInvalidPlatformError,
    XDLNoPlatformSuppliedError,
    XDLPlatformMismatchError,
    XDLInvalidInputError,
    XDLFileNotFoundError,
    XDLInvalidArgsError,
    XDLDoubleCompilationError,
    XDLLanguageUnavailableError,
    XDLInvalidSaveFormatError,
    XDLDurationBeforeCompilationError,
    XDLReagentVolumesBeforeCompilationError,
    XDLInvalidStepsTypeError,
    XDLInvalidEquivalentsInput,
    XDLEquivReferenceNotInReagents,
    XDLAttrDuplicateID,
    XDLXMLInvalidRoot
)
from xdl.hardware import Hardware
from xdl.metadata import Metadata
from xdl.parameters import Parameter
from xdl.platforms.abstract_platform import AbstractPlatform
from xdl.reagents import Reagent
from xdl.blueprints import Blueprint
from xdl.context import Context
from xdl.readwrite.utils import read_file
from xdl.readwrite.xml_interpreter import (
    return_bps_from_folder,
    extract_tags,
    xdl_to_reagent,
    xdl_to_parameter,
    xdl_to_component,
    xdl_to_blueprint,
    steps_from_xdl,
    metadata_from_xdl,
    synthesis_attrs_from_xdl,
    apply_step_record
)
from xdl.readwrite.xml_generator import xdl_to_xml_string
from xdl.readwrite.json import xdl_to_json, xdl_from_json_file, xdl_from_json
from xdl.steps import Step, AbstractBaseStep
from xdl.steps.utils import FTNDuration
from xdl.utils.logging import get_logger
from xdl.utils.vessels import VesselSpec
from xdl.utils.misc import (
    steps_are_equal,
    xdl_elements_are_equal,
    reagent_volumes_table,
    resolve_working_directory
)
from xdl.utils.localisation import get_available_languages
from xdl.variables import Variable

class XDLStepsList(list):
    def __init__(
        self,
        context: Context,
        steps: Optional[List[Step]] = None,
        blueprints: bool = False
    ):
        """Container class for list of XDL steps.

        Args:
            steps (Union[List[Step], List[Tuple[str, Dict[str, Any]]]]): list
                of XDL steps. These can be final, full steps or blueprint step
                templates.
            context (Context): Context container class.
            blueprints (bool, optional): specifies whether there are potentially
                uninstantiated blueprints in steps. Defaults to False.
        """
        self.steps = steps if steps else []
        self.context = context
        self.blueprints = blueprints

        super().__init__(steps)

    def insert(self, index, item):
        if not item.blueprint_spawned:
            setattr(item, 'context', self.context)
        super().insert(index, item)

    def append(self, item):
        if not item.blueprint_spawned:
            item.context = self.context
        super().append(item)

class XDL(object):
    """
    Object for inspecting and manipulating XDL procedure.

    One of ``xdl`` or (``steps``, ``hardware`` and ``reagents``) must be given
    to ``__init__``.

    Args:
        xdl(Union[str, Dict]): Path to XDL file  (.json, .xdl or .xdlexe), XDL
            XML string, or XDL JSON dict.
        steps (List[Step]): List of Step objects.
        hardware (Hardware): Hardware object containing all
            components in XDL.
        parameters (Dict[Str, Any]): Dict of Parameter id's and corresponding
            values, to be used to overwrite any default parameter values.
        reagents (List[Reagent]): List of Reagent objects containing reagents
            used in ``steps``.
        logging_level (int): Logging level to use when creating
            :py:attr:`logger`. Defaults to ``logging.INFO``.
        log_folder (str): Folder to save log files in. If ``None``, logs will
            not be saved to a file.
        platform (AbstractPlatform): Optional. Target platform.
        working_directory (str): working directory for loading XDL blueprints
            from other files. If None, working directory will be set based on
                XDL file location or using the environment variable XDLPATH.

    Raises:
        ValueError: If insufficient args provided to instantiate object.

    Attributes:
        steps (List[Step]): List of Step subclass objects representing
            procedure.
        reagents (List[Reagent]): List Reagent objects representing reagents
            used in :py:attr:`steps`.
        parameters (List[Parameter]): List of Parameter objects that may be used
            in steps with the relevant id.
        platform (AbstractPlatform): Target platform for XDL. Even if not
            physically executing, platform is used to create step trees.
        _xdl_file (str): File name XDL was initialized from. ``None`` if object
            not initialized from file.
        compiled (bool): ``True`` if XDL procedure has been compiled and is
            ready to execute, otherwise ``False``.
        graph_sha256 (str): Graph hash of the graph the procedure was compiled
            with. If procedure has not been compiled, ``None``.
        logger (logging.Logger): Logger object for all your logging needs.
        context (Context): Container for objects required by steps.
        working_directory (str): working directory for loading XDL blueprints
            from other files. If None, working directory will be set based on
                XDL file location or using the environment variable XDLPATH.
    """
    # File name XDL was initialised from
    _xdl_file = None

    # Graph hash contained in <Synthesis> tag if XDL object is from xdlexe file
    graph_sha256 = None

    # True if XDL is loaded from xdlexe, or has been compiled, otherwise False
    # self.compiled == True implies that procedure is ready to execute
    compiled = False

    def __init__(
        self,
        xdl: Union[str, Dict] = None,
        steps: List[Step] = None,
        hardware: Hardware = None,
        reagents: List[Reagent] = None,
        parameters: Dict[str, Any] = None,
        variables: List[Variable] = None,
        logging_level: int = logging.INFO,
        platform: AbstractPlatform = None,
        working_directory: str = None,
        **kwargs
    ) -> None:
        self.context = Context(parent_context=None)
        self._initialize_logging(logging_level)
        self._internal_platform = kwargs.get("internal_platform") or platform
        self._load_platform()
        self.working_directory = resolve_working_directory(
            xdl=xdl,
            working_directory=working_directory
        )
        self.context.update(working_directory=self.working_directory)

        #  assume no blueprints in XDL unless found
        self.major_version = None
        self.blueprints = None
        self._load_xdl(
            xdl,
            steps=steps,
            hardware=hardware,
            reagents=reagents,
            parameters=parameters,
            variables=variables
        )

        self._resolve_invalid_steps()
        self.executor = self.platform.executor(self)
        self.compiled = self.graph_sha256 is not None

        self.context.update(
            reagents=self.reagents,
            parameters=self.parameters)

        self._validate_loaded_xdl()

    ##################
    # Initialization #
    ##################

    def _initialize_logging(self, logging_level: int) -> None:
        """Initialize logger with given logging level."""
        self.logger = get_logger()
        self.logger.setLevel(logging_level)
        self.logging_level = logging_level

    def _load_platform(self) -> None:
        """Initialise given platform. If ``None`` given then initialise
        ``ChemputerPlatform`` otherwise platform should be a subclass of
        ``AbstractPlatform``.

        Raises:
            XDLNoPlatformSuppliedError: No platform given
            XDLInvalidPlatformError: If platform is not ``None`` or a
                subclass of ``AbstractPlatform``.
        """
        if self._internal_platform is None:
            raise XDLNoPlatformSuppliedError()
        elif issubclass(self._internal_platform, AbstractPlatform):
            self.platform = self._internal_platform()
        else:
            raise XDLInvalidPlatformError(self._internal_platform)

    def _load_xdl(
        self,
        xdl: Union[str, Dict],
        steps: List[Step],
        reagents: List[Reagent],
        hardware: Hardware,
        parameters: List[Parameter],
        variables: List[Variable]
    ) -> None:
        """Load XDL from given arguments. Valid argument combinations are
        just xdl, or all of steps, reagents and hardware. xdl can be a path to a
        .xdl, .xdlexe or .json file, or an XML string of the XDL.

        Args:
            xdl (str): Path to .xdl, .xdlexe or .json XDL file, XML string, or
                JSON dict.
            steps (List[Step]): List of Step objects to instantiate XDL with.
            reagents (List[Reagent]): List of Reagent objects to instantiate XDL
                with.
            hardware (Hardware): Hardware object to instantiate XDL with.
            parameters (List[Parameter]): List of Parameter objects to
                instantiate XDL with.
            variables (List[Variable]): List of Variable objects to
                instantiate XDL with.

        Raises:
            XDLFileNotFoundError: xdl file given, but file not found.
            XDLInvalidInputError: xdl is not file or valid XML string.
            XDLInvalidArgsError: Invalid combination of arguments given.
                Valid argument combinations are just xdl, or all of steps,
                reagents and hardware.
        """
        # Fallback metadata if not loaded from file
        self.metadata = Metadata()

        self.parameters = []

        if parameters:
            self.parameters = [Parameter(
                id=p,
                value=parameters[p]) for p in parameters]

        # Load from XDL file or string
        if xdl:
            # Load from JSON dict
            if type(xdl) == dict:
                self._load_xdl_from_json_dict(xdl)

            elif type(xdl) == str:

                # Load from file
                if os.path.exists(xdl):

                    if len(xdl) > 260 and sys.platform.startswith('win'):
                        self.logger.warning(f"WARNING: some Windows machines have \
filepath limits of 260, length of current xdl filepath = {len(xdl)}")

                    self._load_xdl_from_file(xdl)

                # Incorrect file path, raise error.
                elif xdl.endswith(('.xdl', '.xdlexe', '.json')):
                    raise XDLFileNotFoundError(xdl)

                # Load XDL from string, check string is not mismatched file path
                elif '<Synthesis' in xdl and '<Procedure>' in xdl:
                    self._load_xdl_from_xml_string(xdl)

            # Invalid input, raise error
            else:
                raise XDLInvalidInputError(xdl)

        # Initialise XDL from lists of Step, Reagent and Component objects
        elif (steps is not None
              and reagents is not None
              and hardware is not None):
            self.hardware, self.reagents = hardware, reagents

            # add context to step properties before loading them
            for step in steps:
                step.context = self.context
            self._load_steps(steps)
            self.executor = self.platform.executor(self)

        # Invalid combination of arguments given, raise error
        else:
            raise XDLInvalidArgsError()

    def _load_xdl_from_json_dict(self, xdl_json):
        """Load XDL from JSON dict.

        Args:
            xdl_json (Dict): XDL JSON dict.
        """
        parsed_xdl = xdl_from_json(
            xdl_json=xdl_json,
            platform=self.platform,
            context=self.context)
        self._load_steps(parsed_xdl['steps'])
        self.hardware = parsed_xdl['hardware']
        self.reagents = parsed_xdl['reagents']
        self.metadata = parsed_xdl['metadata']
        self.parameters = parsed_xdl['parameters']
        self.variables = parsed_xdl['variables']

    def _load_xdl_from_file(self, xdl_file):
        """Load XDL from .xdl, .xdlexe or .json file.

        Args:
            xdl_file (str): .xdl, .xdlexe or .json file to load XDL from.

        Raises:
            XDLInvalidFileTypeError: If given file is not .xdl, .xdlexe or .json
        """
        file_ext = os.path.splitext(xdl_file)[1]

        # Load from XML .xdl or .xdlexe file
        if file_ext == '.xdl' or file_ext == '.xdlexe':
            self._xdl_file = xdl_file
            xdl_str = read_file(xdl_file)
            self._load_xdl_from_xml_string(xdl_str)

        # Load from .json file
        elif file_ext == '.json':
            parsed_xdl = xdl_from_json_file(
                xdl_json_file=xdl_file,
                platform=self.platform,
                context=self.context)

            if parsed_xdl['root'] == XDL_2_ROOT:
                self.major_version = 2

            self._load_steps(parsed_xdl['steps'])
            self.hardware = parsed_xdl['hardware']
            self.reagents = parsed_xdl['reagents']
            self.metadata = parsed_xdl['metadata']
            self.parameters = parsed_xdl['parameters']
            self.variables = parsed_xdl['variables']
            self.blueprints = parsed_xdl['blueprints']

        # Invalid file type, raise error
        else:
            raise XDLInvalidFileTypeError(file_ext)

    def _load_xdl_from_xml_string(self, xdl_str):
        """Load XDL from XML string.

        Args:
            xdl_str (str): XML string of XDL.
        """
        if type(xdl_str) == str:
            xdl_str = ET.ElementTree(ET.fromstring(xdl_str))

        root = xdl_str.getroot().tag

        if root not in [XDL_1_ROOT, XDL_2_ROOT]:
            raise XDLXMLInvalidRoot(
                invalid_root=root,
                valid_roots=[XDL_1_ROOT, XDL_2_ROOT]
            )

        if root == XDL_2_ROOT:
            self.major_version = 2

        synthesis_tree = xdl_str

        #  check for XDL2 synthesis
        for element in xdl_str.findall('*'):
            if element.tag == 'Synthesis':
                for child in element.findall('*'):
                    if child.tag == 'Procedure':
                        synthesis_tree = ET.ElementTree(element)

        xdl_elems = {
            'steps': extract_tags(
                synthesis_tree, 'Procedure/*', recursive=True
            ),
            'reagents': extract_tags(synthesis_tree, 'Reagents/Reagent'),
            'variables': extract_tags(synthesis_tree, 'Variables/*'),
            'parameters': extract_tags(synthesis_tree, 'Parameters/Parameter'),
            'hardware': extract_tags(synthesis_tree, 'Hardware/Component'),
            'blueprints': extract_tags(xdl_str, 'Blueprint')
            # **kwargs
        }

        self.hardware = Hardware(
            [xdl_to_component(c) for c in xdl_elems['hardware']]
        )
        self.reagents = [xdl_to_reagent(r) for r in xdl_elems['reagents']]
        self.metadata = metadata_from_xdl(xdl_str)

        constructor_parameters = {p.id: p for p in self.parameters}
        self.parameters = [xdl_to_parameter(p) for p in xdl_elems['parameters']]

        # overwrite parameter value
        for param in self.parameters:
            if param.id in constructor_parameters:
                param.value = constructor_parameters[param.id].value

        # or create new parameter
        for param in constructor_parameters:
            if param not in [p.id for p in self.parameters]:
                self.parameters.append(constructor_parameters[param])

        self.variables = [
            self.platform.variable_library[v.tag](**v.attrib)
            for v in xdl_elems['variables']
        ]
        self.blueprints = [xdl_to_blueprint(
            xdl_blueprint_element=bp,
            platform=self.platform,
            context=self.context
        ) for bp in xdl_elems['blueprints']]
        self.procedure_attrs = synthesis_attrs_from_xdl(xdl_str)

        steps, step_record = steps_from_xdl(
            xdl_tree=synthesis_tree,
            platform=self.platform,
            context=self.context,
            blueprints=self.blueprints,
            parameters=self.parameters
        )

        # Loading xdlexe if graph_sha256 in synthesis_attrs
        if 'graph_sha256' in self.procedure_attrs:
            self.graph_sha256 = self.procedure_attrs['graph_sha256']
            assert len(steps['no_section']) == len(step_record)
            for i, step in enumerate(steps['no_section']):
                apply_step_record(step, step_record[i])

        self._load_steps(steps)

    def _load_graph_hash(self, xdl_str: str) -> Optional[str]:
        """Obtain graph hash from given xdl string. If xdl string is not xdlexe,
        there will be no graph hash so return ``None``.
        """
        graph_hash_search = re.search(r'graph_sha256="([a-z0-9]+)"', xdl_str)
        if graph_hash_search:
            self.graph_sha256 = graph_hash_search[1]

    def _validate_loaded_xdl(self):
        """Validate loaded XDL at end of ``__init__``

        Validate that all vessels and reagents used in procedure are declared
        in corresponding sections of XDL.

        Raises:
            XDLReagentNotDeclaredError: If reagent used in step but not declared
            XDLVesselNotDeclaredError: If vessel used in step but not declared
        """
        # Validate all vessels and reagents used in procedure are declared in
        # corresponding sections of XDL. Don't do this if XDL object is compiled
        # (xdlexe) as there will be lots of undeclared vessels from the graph.
        if not self.compiled:

            reagent_ids = [reagent.name for reagent in self.reagents]
            vessel_ids = [vessel.id for vessel in self.hardware]
            parameter_ids = [
                param.id for param in self.parameters
            ] if self.parameters else []

            # make sure no IDs are duplicated across different sections
            all_ids = [*reagent_ids, *vessel_ids, *parameter_ids]

            if sorted(set(all_ids)) != sorted(all_ids):
                duplicates = set([i for i in all_ids if all_ids.count(i) > 1])
                raise XDLAttrDuplicateID(
                    id=str(duplicates),
                    target_class="Reagents, Hardware and Parameter"
                )

            for step in self.steps:
                if not step.blueprint_spawned and type(step) != tuple:
                    step._validate_vessel_and_reagent_props_step(
                        step=step,
                        reagent_ids=reagent_ids,
                        vessel_ids=vessel_ids
                    )
            #  validate XDL2-specific XML blueprints
            if self.major_version == 2:
                self._validate_xdl2_blueprints()

    def _validate_xdl2_blueprints(self):
        """Validate XML Blueprints. Checks that there is no duplication of
        blueprints, reagents or parameters.

        Raises:
            XDLAttrDuplicateID: raised if two or more blueprints, reagents or
                parameters share the same name / id. NOTE: ids must be
                unique across combined main synthesis + blueprints.
            XDLMissingStepError: raised if one or more blueprint step cannot be
                looked up in platform's step library.
        """
        #  check there are no duplicate ids
        for bp in self.blueprints:
            if len([b for b in self.blueprints if b.id == bp.id]) > 1:
                raise XDLAttrDuplicateID(
                    id=bp.id,
                    target_class='Blueprint'
                )

            #  ensure no parameters in blueprint have duplicate parameter ids
            for parameter in bp.internal_parameters:
                matches = [
                    p for p in bp.internal_parameters if p[0] == parameter[0]
                ]

                if len(matches) > 1:
                    raise XDLAttrDuplicateID(
                        id=parameter[0],
                        target_class='Parameter'
                    )

            #  eensure no reagents in blueprint have duplicate reagents ids
            for reagent in bp.reagents:
                matches = [r for r in bp.reagents if r[1] == reagent[0]]
                if len(matches) > 1:
                    raise XDLAttrDuplicateID(
                        id=reagent[0],
                        target_class='Reagent'
                    )

            reagent_ids = [reagent[0] for reagent in bp.reagents]
            vessel_ids = [vessel[0] for vessel in bp.hardware]
            parameter_ids = [
                param[0] for param in bp.internal_parameters
            ] if bp.internal_parameters else []

            # make sure no IDs are duplicated across different sections
            all_ids = [*reagent_ids, *vessel_ids, *parameter_ids]
            if sorted(set(all_ids)) != sorted(all_ids):
                duplicates = set([i for i in all_ids if all_ids.count(i) > 1])
                raise XDLAttrDuplicateID(
                    id=str(duplicates),
                    target_class="Blueprint Reagents, Hardware and Parameter"
                )

    def _load_steps_from_blueprints(self):
        """Loads steps from XDL XMLBLueprint Step templates.
        """
        final_steps = []

        for step in self.steps:
            substeps = []
            substeps.extend(self._instantiate_step(step))
            if hasattr(step, 'children'):
                child_steps = []
                for child_step in step.children:
                    child_steps.extend(self._instantiate_step(child_step))
                step.children = child_steps
            if final_steps:
                final_steps.extend(substeps)
            else:
                final_steps = XDLStepsList(
                    steps=substeps,
                    context=self.context
                )
        self.steps = final_steps

    def _instantiate_step(self, step: Step) -> List[Step]:

        steps = []
        if step.blueprint_step:
            blueprint_steps = self._instantiate_steps_from_blueprint(step)
            if steps:
                steps.extend(blueprint_steps)
            else:
                steps = blueprint_steps
        else:
            if steps:
                steps.append(step)
            else:
                steps = XDLStepsList(
                    steps=[step],
                    context=self.context
                )
        return steps

    def _instantiate_steps_from_blueprint(
        self,
        blueprint_step: Step
    ) -> Optional[List[Step]]:

        final_steps = []

        if blueprint_step.blueprint_step:
            blueprint = copy(self._lookup_blueprint(blueprint_step.name))

            # need to give blueprint access to xdl bp step so that it can use
            # init props to resolve equiv references when spawning context
            blueprint._xdl_bp_step = blueprint_step

            bp_equiv_reference = blueprint_step.init_props.get(
                'equiv_reference'
            )
            bp_equiv_amount = blueprint_step.init_props.get('equiv_amount')

            # if not bp-specific equivalence references, use context
            if not bp_equiv_reference or not bp_equiv_amount:
                if hasattr(self.context, 'equiv_reference'):
                    bp_equiv_reference = self.context.equiv_reference
                    bp_equiv_amount = self.context.equiv_amount

            blueprint.context = blueprint.spawn_context(
                equiv_reference=bp_equiv_reference,
                equiv_amount=bp_equiv_amount
            )
            blueprint.context.update(parent_context=self.context)
            blueprint_substeps = blueprint.spawn_steps_from_bp_step(
                xdl_bp_step=blueprint_step,
                xdl_reagents=self.reagents,
                xdl_hardware=self.hardware,
                xdl_parameters=self.parameters,
                xdl_variables=self.variables,
            )

            for bp_step in blueprint_substeps:
                if final_steps:
                    final_steps.append(bp_step)
                else:
                    final_steps = XDLStepsList(
                        steps=[bp_step],
                        context=blueprint.context,
                        blueprints=False
                    )
        return final_steps

    def _load_steps(
            self, steps: Union[List[Step], Dict[str, List[Step]]]) -> None:
        """Load steps. Called from constructor. If procedure sections are used
        steps are flattened into :py:attr:`steps`, but UUIDs are linked to
        sections so that steps can be saved into correct sections when
        generating files.

        Args:
            steps (Union[List[Step], Dict[str, List[Step]]]): EIther a simple
                list of steps if procedure sections are not being used.
                Otherwise a dict with keys 'no_section', 'prep', 'reaction',
                'workup', 'purification', and values of lists of steps.
        """
        self.steps = XDLStepsList(steps=[], context=self.context)
        self.no_section_steps = []
        self.prep_steps = []
        self.reaction_steps = []
        self.workup_steps = []
        self.purification_steps = []

        #  assume no blueprint steps by default
        blueprints = False

        #  check whether XDL2; if so, there are potnetially uninstantiated
        #  blueprint steps in step list
        if self.major_version == 2:
            blueprints = True

        # Load simple list of steps with no sections
        if type(steps) == list:
            self.steps = XDLStepsList(
                steps=steps,
                context=self.context,
                blueprints=blueprints
            )
            self.no_sections_steps = [step.uuid for step in steps]

        # Load steps passed by sections
        elif type(steps) == dict:

            self.steps = XDLStepsList(
                steps=[],
                context=self.context,
                blueprints=blueprints
            )
            # Loose steps with no section
            for step in steps['no_section']:
                self.steps.append(step)
                if isinstance(step, Step):
                    self.no_section_steps.append(step.uuid)

            # Prep steps
            for step in steps['prep']:
                self.steps.append(step)
                if isinstance(step, Step):
                    self.prep_steps.append(step.uuid)

            # Reaction steps
            for step in steps['reaction']:
                self.steps.append(step)
                if isinstance(step, Step):
                    self.reaction_steps.append(step.uuid)

            # Workup steps
            for step in steps['workup']:
                self.steps.append(step)
                if isinstance(step, Step):
                    self.workup_steps.append(step.uuid)

            # Purification stepss
            for step in steps['purification']:
                self.steps.append(step)
                if isinstance(step, Step):
                    self.purification_steps.append(step.uuid)

        else:
            raise XDLInvalidStepsTypeError(type(steps))

    ###############
    # Information #
    ###############

    def human_readable(self, language='en') -> str:
        """Return human-readable English description of XDL procedure.

        Arguments:
            language (str): Language code corresponding to language that should
                be used. If language code not supported error message will be
                logged and no human_readable text will be logged.

        Returns:
            str: Human readable description of procedure.
        """
        s = ''
        # Get available languages
        available_languages = get_available_languages(
            self.platform.localisation)

        # Print human readable for every step.
        if language in available_languages:
            for i, step in enumerate(self.steps):
                s += f'{i+1}) {step.human_readable(language=language)}\n'

        # Language unavailable, raise error
        else:
            raise XDLLanguageUnavailableError(language, available_languages)

        return s

    def duration(self, fmt=False) -> Union[int, str]:
        """Estimated duration of procedure. It is approximate but should give a
        give a rough idea how long the procedure should take.

        Returns:
            int: Estimated runtime of procedure in seconds.
        """
        # If not compiled, raise error
        if not self.compiled:
            raise XDLDurationBeforeCompilationError()

        # Calculate duration
        duration = FTNDuration(0, 0, 0)
        for step in self.steps:
            duration += step.duration(self.executor._graph)

        # Return formatted time string
        if fmt:
            min_duration = datetime.timedelta(seconds=duration.min)
            most_likely_duration = datetime.timedelta(
                seconds=duration.most_likely)
            max_duration = datetime.timedelta(seconds=duration.max)
            return tabulate.tabulate([
                ['Min duration', min_duration],
                ['Estimated duration', most_likely_duration],
                ['Max duration', max_duration],
            ], tablefmt='plain')

        # Return duration in seconds
        return duration

    def reagent_volumes(self, fmt=False) -> Dict[str, float]:
        """Compute volumes used of all liquid reagents in procedure and return
        as dict.

        Returns:
            Dict[str, float]: Dict of ``{ reagent_name: volume_used... }``
        """
        # Not compiled, raise error
        if not self.compiled:
            raise XDLReagentVolumesBeforeCompilationError()

        # Calculate volume of liquid reagents consumed by procedure
        reagents_consumed = {}

        for step in self.steps:
            step_reagents_consumed = step.reagents_consumed(
                self.executor._graph)
            for reagent, volume in step_reagents_consumed.items():
                if volume:
                    if reagent in reagents_consumed:
                        reagents_consumed[reagent] += volume
                    else:
                        reagents_consumed[reagent] = volume

        # Return pretty printed table str
        if fmt:
            return reagent_volumes_table(reagents_consumed)

        # Return Dict[str, float] of reagent volumes consumed by procedure.
        return reagents_consumed

    @property
    def base_steps(self) -> List[AbstractBaseStep]:
        """List of base steps of XDL procedure.

        Returns:
            List[AbstractBaseStep]: List of base steps of XDL procedure.
        """
        base_steps = []
        for step in self.steps:
            base_steps.extend(step.base_steps)
        return base_steps

    @property
    def vessel_specs(self) -> Dict[str, VesselSpec]:
        """Get specification of every vessel in procedure."""
        vessel_specs = {}
        for step in self.steps:
            for prop, spec in step.vessel_specs.items():
                vessel = step.properties[prop]
                if vessel in vessel_specs:
                    vessel_specs[vessel] += spec
                else:
                    vessel_specs[vessel] = spec
        return vessel_specs

    #########
    # Tools #
    #########

    def scale_procedure(self, scale: float) -> None:
        """Scale all volumes and masses in procedure.

        Args:
            scale (float): Number to scale all volumes and masses by.
        """
        for step in self.steps:
            self._apply_scaling(step, scale)

    def _apply_scaling(self, step: Step, scale: float) -> None:
        """Apply scale to steps, recursively applying to any child steps if the
        step has the attribute 'children', e.g. ``Repeat`` steps.

        Args:
            step (Step): Step to apply scaling to.
            scale (float): Amount to scale volumes and masses.
        """
        step.scale(scale)
        if hasattr(step, 'children') and step.children:
            for substep in step.children:
                self._apply_scaling(substep, scale)

    def graph(
        self,
        graph_template=None,
        save=None,
        **kwargs
    ):
        """Return graph to run procedure with, built on template.

        Returns:
            Dict: JSON node link graph as dictionary.
        """
        return self.platform.graph(
            self,
            template=graph_template,
            save=save,
            **kwargs
        )

    def prepare_for_execution(
        self,
        graph_file: str = None,
        interactive: bool = True,
        save_path: str = None,
        sanity_check: bool = True,
        equiv_reference: str = None,
        equiv_amount: str = None,
        **kwargs
    ) -> None:
        """Check hardware compatibility and prepare XDL for execution on given
        setup.

        Args:
            graph_file (str, optional): Path to graph file. May be GraphML file,
                JSON file with graph in node link format, or dict containing
                graph in same format as JSON file.
            equiv_reference (str, optional): reagent to act as a reference
                when calculating equivalents.
            equiv_amount (str, optional): amount of reference reagent equal to
                one equivalent (including units) e.g "2.0 g".
                Valid units include mol, g, mL.

        """

        # Not already compiled, try to compile procedure.
        if not self.compiled:

            # Get XDLEXE save path from name of _xdl_file used to instantiate
            # XDL object.
            if self._xdl_file:
                save_path = self._xdl_file.replace('.xdl', '.xdlexe')

            if (equiv_amount and not equiv_reference) or (
                not equiv_amount and equiv_reference
            ):
                raise XDLInvalidEquivalentsInput(equiv_amount, equiv_reference)

            #  equiv_reference must be in reagents
            if (
                equiv_reference
                and equiv_reference not in [r.name for r in self.reagents]
            ):
                raise XDLEquivReferenceNotInReagents(
                    self.reagents,
                    equiv_reference
                )

            # update context with equivalence amount and reference, if supplied
            if equiv_amount and equiv_reference:
                self.context.update(
                    equiv_reference=equiv_reference,
                    equiv_amount=equiv_amount,
                    reagents=self.reagents
                )

            self._load_steps_from_blueprints()

            # Compile procedure
            self.executor.prepare_for_execution(
                graph_file,
                interactive=interactive,
                sanity_check=sanity_check,
                **kwargs
            )

            # Save XDLEXE, switch self.compiled flag to True, and log reagent
            # volumes consumed by procedure and estimated duration.
            if self.executor._prepared_for_execution:

                # Save XDLEXE
                self.graph_sha256 = self.executor._graph_hash()
                if save_path:
                    xdlexe = xdl_to_xml_string(
                        self,
                        graph_hash=self.graph_sha256,
                        full_properties=True,
                        full_tree=True
                    )
                    with open(save_path, 'w') as fd:
                        fd.write(xdlexe)

                # Switch self.compiled flag to True and log procedure info
                self.compiled = True
                self.logger.info(
                    f'Reagents Consumed\n{self.reagent_volumes(fmt=True)}\n')

                # On really long procedures, this can break the ChemIDE
                # self.logger.info(f'{self.duration(fmt=True)}\n')

        # XDL object already compiled, raise error
        elif self.major_version != 2:
            raise XDLDoubleCompilationError()

    def _lookup_blueprint(self, blueprint_id: str) -> Blueprint:
        """Lookup Blueprint object from str id.

        Args:
            blueprint_id (str): id for target Blueprint object.

        Returns:
            Blueprint: Blueprint object.
        """
        for blueprint in self.blueprints:
            if blueprint.id == blueprint_id:
                return blueprint

    def _resolve_invalid_steps(self):
        """ Attempts to resolve any invalid steps as Blueprint steps
        from blueprints present in the working_directory.

        Retrieves list of Blueprints present in working_directory and
        adds them to self.blueprints if their 'id' matches an invalid_step tag.
        """
        if hasattr(self.context, 'invalid_steps'):
            if self.working_directory and self.context.invalid_steps:
                wd_bps = return_bps_from_folder(
                    folder=self.working_directory,
                    context=self.context,
                    platform=self.platform
                )

                for s in self.context.invalid_steps:
                    matching_bps = [bp for bp in wd_bps if (bp.id == s)]
                    if matching_bps:

                        # raise error if more than 1 matching blueprint is found
                        if len(matching_bps) > 1:
                            raise XDLError(f'More than one blueprint found ({matching_bps}) for \
                                {s} in {self.working_directory}.')
                        else:
                            self.blueprints.append(matching_bps[0])

                    # raise error if step cannot be resolved from blueprints
                    else:
                        raise XDLError(f'{s} is not a valid step type.')

            # raise error if invalid steps cannot be resolved
            if not self.working_directory and self.context.invalid_steps:
                raise XDLError(
                    f'{self.context.invalid_steps} are not a valid step types.')

    def execute(
        self,
        platform_controller: Any,
        step: int = None,
        interactive: bool = True,
        tracer: List[Dict] = None,
    ) -> None:
        """Execute XDL using given platform controller object.
        XDL object must either be loaded from a xdlexe file, or it must have
        been prepared for execution.

        Args:
            platform_controller (Any): Platform controller object instantiated
            with modules and graph to run XDL on.
        """
        self.tracer = tracer or []

        # Check step not accidentally passed as platform controller
        if type(platform_controller) in [int, str, list, dict]:
            raise XDLInvalidPlatformControllerError(platform_controller)

        # Check XDL object has been compiled
        if self.compiled:

            # Execute full procedure
            if step is None:
                self.executor.execute(
                    platform_controller,
                    interactive,
                    tracer=tracer
                )

            # Execute individual step.
            else:
                # Step index given
                if type(step) == int:
                    step_index = step

                    # Check step index is valid.
                    try:
                        step = self.steps[step_index]
                    except IndexError:
                        raise XDLStepIndexError(step_index, len(self.steps))

                # Step object given.
                elif isinstance(step, Step):
                    try:
                        step_index = self.steps.index(step)
                    except ValueError:
                        raise XDLStepNotInStepsListError(step)

                # Execute step
                self.executor.execute_step(
                    platform_controller,
                    step,
                    step_indexes=[step_index],
                    tracer=tracer,
                )

        # XDL object not compiled, raise error
        else:
            raise XDLExecutionBeforeCompilationError()

    ##########
    # Output #
    ##########

    def as_string(self) -> str:
        """Return XDL str of procedure."""
        return xdl_to_xml_string(self)

    def as_json(self) -> Dict:
        """Return JSON dict of procedure."""
        return xdl_to_json(self)

    def as_json_string(self, pretty=True) -> str:
        """Return JSON str of procedure."""
        xdl_json = xdl_to_json(self)
        if pretty:
            return json.dumps(xdl_json, indent=2)
        return json.dumps(xdl_json)

    def save(
        self,
        save_file: str,
        file_format: str = 'xml'
    ) -> str:
        """Save as XDL file.

        Args:
            save_file (str): File path to save XDL to.
            full_properties (bool): If True, all properties will be included.
                If False, only properties that differ from their default values
                will be included.
                Including full properties is recommended for making XDL files
                that will stand the test of time, as defaults may change in new
                versions of XDL.
        """
        # Save XML
        if file_format == 'xml':
            xml_string = xdl_to_xml_string(self)
            with open(save_file, 'w') as fd:
                fd.write(xml_string)

        # Save JSON
        elif file_format == 'json':
            with open(save_file, 'w') as fd:
                json.dump(
                    xdl_to_json(self),
                    fd, indent=2
                )

        # Invalid file format given, raise error
        else:
            raise XDLInvalidSaveFormatError(file_format)

    #################
    # Magic Methods #
    #################

    def __setattr__(self, name: str, value: Any):
        """
        Overwrite of setattr for XDL object to ensure that certain attrs
        (listed in `CORE_CONTEXT_ATTRS`) are always kept up-to-date in context.
        This way there is no need to worry about continuously updating context
        for these attrs.

        Args:
            name (str): attr.
            value (Any): value for attribute.
        """

        #  set the attribute as normal - both for core context attrs and
        #  regularattrs
        object.__setattr__(self, name, value)

        #  update context if attr is one of the core context attributes
        if name in CORE_CONTEXT_ATTRS:
            self.context.update(**{name: value})

            if self.blueprints:
                for blueprint in self.blueprints:
                    if hasattr(blueprint, 'context'):
                        blueprint.context.parent_context.update(**{name: value})

    def __str__(self):
        return self.as_string()

    def __add__(self, other: 'XDL') -> 'XDL':
        """Allow two XDL objects to be added together. Steps, reagents and
        components of this object are added to the new object lists first,
        followed by the same lists of the other object.

        The final XDL reagents and components will be a set of the two original
        XDL objects.
        """
        # Two platforms do not match, raise error
        if type(self.platform) != type(other.platform):
            raise XDLPlatformMismatchError

        reagents, steps, components, parameters = [], [], [], []
        for xdl_obj in [self, other]:
            reagents.extend(xdl_obj.reagents)
            steps.extend(xdl_obj.steps)
            components.extend(list(xdl_obj.hardware))
            parameters.extend(xdl_obj.parameters)

        reagents = list(set(reagents))
        components = list(set(components))
        parameters = list(set(parameters))

        # Adding 2 XDL objects together should have the same platform
        # so just use the __class__ of the current instance
        new_xdl_obj = XDL(
            steps=steps,
            reagents=reagents,
            hardware=components,
            parameters=parameters,
            platform=self.platform.__class__
        )
        return new_xdl_obj

    def __eq__(self, other: 'XDL') -> bool:
        """Compare equality of XDL objects based on steps, reagents and
        hardware. Steps are compared based step types and properties, including
        all substeps and child steps. Reagents and Components are compared
        based on properties.
        """
        if type(other) != XDL:
            # Don't raise NotImplementedError here as it causes unnecessary
            # crashes for example `if xdl_obj == None: ...`.
            return False

        # Compare lengths of lists first.
        if len(self.steps) != len(other.steps):
            return False
        if len(self.reagents) != len(other.reagents):
            return False
        if len(self.hardware.components) != len(other.hardware.components):
            return False

        # Detailed comparison of all step types and properties, including all
        # substeps and children.
        for i, step in enumerate(self.steps):
            if not steps_are_equal(step, other.steps[i]):
                return False

        # Compare properties of all reagents
        for i, reagent in enumerate(self.reagents):
            if not xdl_elements_are_equal(reagent, other.reagents[i]):
                return False

        # Compare properties of all components
        for i, component in enumerate(self.hardware.components):
            if not xdl_elements_are_equal(
                    component, other.hardware.components[i]):
                return False

        return True
