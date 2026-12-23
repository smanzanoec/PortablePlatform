"""
..module:: executor.executor
    :platform: Windows, Unix
    :synopsis: Executes all XDL steps from the given XDL object.
                Steps set up in prepare_for_execution before running.

"""

from typing import Any, Union

from chempiler import ChempilerGraph
from commanduinolabware import CommanduinoLabware
from networkx import MultiDiGraph

# XDL
from xdl.execution.abstract_executor import AbstractXDLExecutor
from xdl.readwrite import xdl_to_xml_string
from xdl.steps import NON_RECURSIVE_ABSTRACT_STEPS, AbstractDynamicStep, Step

from ..steps import CleanBackbone
from ..utils.execution import get_chempiler
from .cleaning import add_cleaning_steps, get_cleaning_schedule, verify_cleaning_steps
from .errors import XDLNoSolventsError
from .graph import graph_hash, hardware_from_graph

# Relative
from .hardware_mapping import (
    check_hardware_compatibility,
    get_hardware_map,
    map_hardware_to_steps,
)
from .implied_properties import add_all_volumes, assign_background_readings_callback
from .implied_steps import (
    add_in_final_shutdown,
    set_all_stir_speeds,
    start_recording,
    start_sensors,
)
from .optimize import (
    optimize_separation_steps,
    remove_pointless_dry_return_to_rt,
    tidy_up_procedure,
)
from .utils import add_default_ports_to_step
from .validation import check_enough_buffer_flasks, validate_ports


class BaristabotExecutor(AbstractXDLExecutor):

    _graph = None
    """Class to execute XDL objects. To execute first call
    prepare_for_execution then execute.

    Args:
        xdl (XDL): XDL object to execute.

    Inherits:
        AbstractXDLExecutor: Generic XDL Executor class
    """

    def _graph_hash(self, graph: MultiDiGraph = None):
        """Override default hash with Chemputer specific graph hash."""
        if graph is None:
            graph = self._graph
        return graph_hash(graph)

    def add_internal_properties(self, graph: MultiDiGraph, steps: list[Step]) -> None:
        """Recursively add internal properties to all steps and substeps
        in given list of steps. This is used instead of
        AbstractXDLExecutor method as default ports need to be added
        just before internal properties.

        Args:
            steps (List[Step]): List of steps to add internal properties to.
        """

        # Iterate through each step
        for step in steps:
            # Have to add default ports here, as they alter the steps list so
            # step list update needs to happen before adding internal properties
            # to substeps.
            add_default_ports_to_step(graph, step)

            # Prepare the step for execution
            step.on_prepare_for_execution(graph)

            # Special case for Dynamic steps
            if isinstance(step, AbstractDynamicStep):
                step.prepare_for_execution(graph, self)

            # If the step has children, add internal properties to all children
            if "children" in step.properties:
                self.add_internal_properties(graph, step.children)

            # Recursive steps, add internal proerties to all substeps
            if not isinstance(step, NON_RECURSIVE_ABSTRACT_STEPS):
                self.add_internal_properties(graph, step.steps)

    #####################
    # ADD IMPLIED STEPS #
    #####################

    def _add_implied_steps(self, interactive: bool = True) -> None:
        """Add extra steps implied by explicit XDL steps. These steps
        may be cleaning or transfer steps that should be expected but
        not explicitly defined by the user.

        Args:
            interactive (bool, optional): Ask the user for input on step
                                        information. Defaults to True.
        """

        # Automatically add cleaning steps
        if self._auto_clean:
            # Check there are cleaning solvents available
            cleaning_solvents = get_cleaning_schedule(self._xdl)
            if cleaning_solvents[0] is None:
                raise XDLNoSolventsError("No solvents found in graph for cleaning")

            # Add steps to clean the backbone of Baristabot
            add_cleaning_steps(self._xdl)
            self.add_internal_properties(self._graph, self._xdl.steps)

            # Interactive mode, ask the user for more information
            if interactive:
                # Ask the user to verify solvents used in cleaning
                verify = None
                while verify not in ["y", "n", ""]:
                    verify = input(
                        "Verify solvents used in backbone and vessel \
    cleaning? (y, [n])\n"
                    )

                # Verify the cleaning steps
                if verify == "y":
                    verify_cleaning_steps(self._xdl)

        # Set stir speeds of stirrers to default at start of procedure
        set_all_stir_speeds(self._xdl.steps)

    ##################
    # PUBLIC METHODS #
    ##################

    def prepare_block_for_execution(
        self, graph: ChempilerGraph, block: list[Step]
    ) -> None:
        """Prepare block of AbstractDynamicStep for execution.

        Args:
            graph_file (Union[str, Dict]): Path to graph file. May be GraphML
                file, JSON file with graph in node link format, or dict
                containing graph in same format as JSON file.
        """
        # Graph is already Networkx object, proceed
        self._graph = graph

        # Get the hardware from the graph
        self._graph_hardware = hardware_from_graph(self._graph)

        # Add all internal properties to steps
        self.add_internal_properties(self._graph, steps=block)

        # Validate all ports for each step
        validate_ports(self._graph, block)

        # Convert implied properties to concrete values.
        remove_pointless_dry_return_to_rt(steps=block)

        # Optimise the Separation steps
        optimize_separation_steps(steps=block)

        # Set all stirring rates for each Step
        set_all_stir_speeds(steps=block)

        # Add all internal properties to steps
        self.add_internal_properties(self._graph, steps=block)

    def prepare_for_execution(
        self,
        graph_file: Union[str, dict],
        interactive: bool = True,
        save_path: str = "",
        sanity_check: bool = True,
        auto_clean: bool = False,
        filter_dead_volume_method: str = "solvent",
        filter_dead_volume_solvent: str = None,
        organic_cleaning_solvent: str = None,
        hardware_map: list[dict] = None,
        testing: bool = False,
        device_modules: list = None,
        full_procedure: bool = True,
    ) -> None:
        """Prepare the XDL for execution on Baristabot corresponding to
        the given graph. Any one of graphml_file, json_data, or
        json_file must be given.

        Args:
            graph_file (Union[str, Dict]): Dictionary representing graph or
                                            filepath to graph.

            interactive (bool, optional): Prompt user to confirm certain steps.
                                            Defaults to True.

            save_path (str, optional): Path to save any output files to.
                                        Defaults to ''.

            sanity_check (bool, optional): Perform sanity checks on XDL steps.
                                            Defaults to True.

            auto_clean (bool, optional): Automatically determine cleaning steps
                                            for the platform. Defaults to True.

            filter_dead_volume_method (str, optional): How to filter the dead
                                            volume in Filter steps.
                                            Defaults to 'solvent'.

            filter_dead_volume_solvent (str, optional): Solvent to use if
                                            filter_dead_volume_method
                                            is set to solvent. Defaults to None.

            organic_cleaning_solvent (str, optional): Which organic solvent to
                                            use for Cleaning steps.
                                            Defaults to None.

            hardware_map (List[Dict], optional): Specic mapping of hardware IDs
                                            in XDL file to those of the graph.

            testing (bool, optional): Testing run. Defaults to False.

        Raises:
            XDLError: Missing the required number of Buffer flasks
        """
        if device_modules is None:
            device_modules = []

        self.add_process_steps(
            graph_file,
            interactive=interactive,
            save_path=save_path,
            sanity_check=sanity_check,
            auto_clean=auto_clean,
            filter_dead_volume_method=filter_dead_volume_method,
            filter_dead_volume_solvent=filter_dead_volume_solvent,
            organic_cleaning_solvent=organic_cleaning_solvent,
            hardware_map=hardware_map,
            testing=testing,
            device_modules=device_modules,
            full_procedure=full_procedure,
        )
        self.optimize_and_compile(
            graph_file, save_path, sanity_check, device_modules=device_modules
        )

    def add_process_steps(
        self,
        graph_file: Union[str, dict],
        interactive: bool = True,
        save_path: str = "",
        sanity_check: bool = True,
        auto_clean: bool = False,
        filter_dead_volume_method: str = "solvent",
        filter_dead_volume_solvent: str = None,
        organic_cleaning_solvent: str = None,
        hardware_map: list[dict] = None,
        testing: bool = False,
        device_modules: list = None,
        full_procedure: bool = True,
    ) -> None:
        """Prepare the XDL for execution on a Baristabot corresponding
        to the given graph. Any one of graphml_file, json_data, or
        json_file must be given.

        Args:
            graph_file (Union[str, Dict]): Dictionary representing graph or
                                            filepath to graph.

            interactive (bool, optional): Prompt user to confirm certain steps.
                                            Defaults to True.

            save_path (str, optional): Path to save any output files to.
                                        Defaults to ''.

            sanity_check (bool, optional): Perform sanity checks on XDL steps.
                                            Defaults to True.

            auto_clean (bool, optional): Automatically determine cleaning steps
                                            for the platform. Defaults to True.

            filter_dead_volume_method (str, optional): How to filter the dead
                                            volume in Filter steps.
                                            Defaults to 'solvent'.

            filter_dead_volume_solvent (str, optional): Solvent to use if
                                            filter_dead_volume_method
                                            is set to solvent. Defaults to None.

            organic_cleaning_solvent (str, optional): Which organic solvent to
                                            use for Cleaning steps.
                                            Defaults to None.

            hardware_map (List[Dict], optional): Specic mapping of hardware IDs
                                            in XDL file to those of the graph.

            testing (bool, optional): Testing run. Defaults to False.

        Raises:
            XDLError: Missing the required number of Buffer flasks
        """
        if device_modules is None:
            device_modules = []

        # The reason for this is that when Chempiler is instantiated during
        # `prepare_for_execution` it does so in simulation mode. Any
        # CommanduinoLabware devices will initialise the CommanduinoLabware
        # singleton in simulation mode. Any attempt thereafter to initialise
        # Chempiler (and therefore the CommanduinoLabware singleton) in
        # non-simulation mode will raise an error saying real and simulated
        # devices cannot be mixed. This resets the singleton so that it can
        # be reinitialised within the same script.
        CommanduinoLabware.reset()

        # Set all instance variables
        self._auto_clean = auto_clean
        self._filter_dead_volume_method = filter_dead_volume_method
        self._filter_dead_volume_solvent = filter_dead_volume_solvent
        self._organic_cleaning_solvent = organic_cleaning_solvent

        # Run with no autoclean and interactive mode in testing environment
        if testing:
            self._auto_clean = interactive = False

        # Not prepared for execution yet
        if not self._prepared_for_execution:
            # Load the graph
            self._chempiler = get_chempiler(graph_file, device_modules)
            self._graph = self._chempiler.graph

            # Load graph, make Hardware object from graph, and map nearest
            # waste vessels to every node.

            # Create hardware objects from graph
            self._graph_hardware = hardware_from_graph(self._graph)

            # Check hardware compatibility
            check_hardware_compatibility(self._xdl.hardware, self._graph_hardware)

            # Map graph hardware to steps.
            # _map_hardware_to_steps is called twice so that
            # _xdl.iter_vessel_contents has all vessels to play with
            # during _add_implied_steps.
            # If a specific hardware map is not given, uses the default
            # generated map. Specific maps are used in parallelisation.
            if not hardware_map:
                self.hardware_map = get_hardware_map(self._xdl.hardware, self._graph)
            else:
                self.hardware_map = hardware_map

            map_hardware_to_steps(self._graph, self._xdl.steps, self.hardware_map)

            # Check the total number of buffer flasks present in the graph
            # against the number required by the procedure.
            # This is done during sanity checks, however there could be a
            # problem if two steps try to use the same flask as it will not
            # get cleaned inbetween uses.
            # TODO: This check should be extended to make sure that buffer
            # flasks are not being shared between steps, and that if they
            # are appropriate cleaning should take place.
            check_enough_buffer_flasks(self._graph, self._xdl.steps)

            # Add internal properties to each step
            self.add_internal_properties(self._graph, self._xdl.steps)

            # Perform sanity checks if set on each Step
            if sanity_check:
                self.perform_sanity_checks(self._xdl.steps)

            # Validate ports for each step
            validate_ports(self._graph, self._xdl.steps)

            # Add in steps implied by explicit steps.
            self._add_implied_steps(interactive=interactive)

            # Add internal properties to each step
            self.add_internal_properties(self._graph, self._xdl.steps)

            # Perform sanity checks if set on each Step
            if sanity_check:
                self.perform_sanity_checks(self._xdl.steps)

            # Remove pointless steps
            remove_pointless_dry_return_to_rt(self._xdl.steps)

            # Add writing file threads
            start_sensors(self._xdl.steps)

            # Check if user wants to record
            if testing:
                answer = "n"
            else:
                answer = None
                while answer not in ["y", "n", "yes", "no"]:
                    answer = input("Would you like to record?  ")

            if answer.lower() in ("yes", "y"):
                # Add start camera
                start_recording(self._xdl.steps)

            if full_procedure:
                # Add in the Shutdown step to the end of the Step list
                add_in_final_shutdown(self._xdl.steps)

            else:
                # Remove first CleanBackbone step if XDL is not for full
                # procedure. Paralleliser handles this first step itself,
                # and this step shouldn't be duplicated for multiple
                # parallel blocks
                for i, step in enumerate(self._xdl.steps):
                    if isinstance(step, CleanBackbone):
                        self._xdl.steps.pop(i)
                        break

            # Assigning callback function for dynamic steps with sensors
            # Feedback
            assign_background_readings_callback(self._xdl.steps)

            if save_path:
                self._xdl.save(save_path)

            # The reason for this is that when Chempiler is instantiated during
            # `prepare_for_execution` it does so in simulation mode. Any
            # CommanduinoLabware devices will initialise the CommanduinoLabware
            # singleton in simulation mode. Any attempt thereafter to initialise
            # Chempiler (and therefore the CommanduinoLabware singleton) in
            # non-simulation mode will raise an error saying real and simulated
            # devices cannot be mixed. This resets the singleton so that it can
            # be reinitialised within the same script.
            CommanduinoLabware.reset()

    def optimize_and_compile(
        self,
        graph_file: Union[str, dict],
        save_path: str = "",
        sanity_check: bool = True,
        device_modules: list = None,
    ):
        if device_modules is None:
            device_modules = []

        # Load the graph
        if self._graph is None:
            self._chempiler = get_chempiler(graph_file, device_modules)
            self._graph = self._chempiler.graph

        # Load graph, make Hardware object from graph, and map nearest
        # waste vessels to every node.

        # Create hardware objects from graph
        self._graph_hardware = hardware_from_graph(self._graph)

        # Check hardware compatibility
        check_hardware_compatibility(self._xdl.hardware, self._graph_hardware)

        self.add_internal_properties(self._graph, self._xdl.steps)

        # These have to come here as they need the exact knowledge of vessel
        # contents provided by iter_vessel_contents. However this requires that
        # internal props have been added and the procedure is in as complete a
        # state as possible to get accurate vessel volumes, hence why this is
        # here rather than nearer the beginning of the compilation sequence.
        #
        # In the future it would be good if iter_vessel_contents could work on
        # high level steps that have not been compiled, so these properties
        # could be added in add_process_steps.
        add_all_volumes(self._graph, self._graph_hardware, self._xdl.steps)

        # The updates to volume properties in
        # add_filter_volumes means that steps lists may have been regenerated
        # and new steps may need internal properties added.
        self.add_internal_properties(self._graph, self._xdl.steps)

        # Perform sanity checks if set on each Step
        if sanity_check:
            self.perform_sanity_checks(self._xdl.steps)

        # Optimise procedure.
        tidy_up_procedure(
            self._graph, self._graph_hardware, self._chempiler, self._xdl.steps
        )

        # Prepared for execution now
        self._prepared_for_execution = True

        # Saving here as this method not currently called from XDL object, only
        # called directly from executor so saving not done in XDL method.
        # This results in a double save when this is called from
        # XDL.prepare_for_execution but that doesn't really matter.
        if save_path:
            self.save_xdlexe(save_path)

        # The reason for this is that when Chempiler is instantiated during
        # `prepare_for_execution` it does so in simulation mode. Any
        # CommanduinoLabware devices will initialise the CommanduinoLabware
        # singleton in simulation mode. Any attempt thereafter to initialise
        # Chempiler (and therefore the CommanduinoLabware singleton) in
        # non-simulation mode will raise an error saying real and simulated
        # devices cannot be mixed. This resets the singleton so that it can
        # be reinitialised within the same script.
        CommanduinoLabware.reset()

    def execute(
        self,
        platform_controller: Any,
        interactive=True,
        tracer: list[dict] = None,
    ) -> None:
        platform_controller.interactive = interactive
        return super().execute(platform_controller, tracer=tracer)

    def save_xdlexe(self, save_path: str):
        """Save XDLEXE file to given save path.

        This should be called after
        ``prepare_for_execution``.
        """
        with open(save_path, "w") as fd:
            fd.write(
                xdl_to_xml_string(
                    self._xdl,
                    graph_hash=self._graph_hash(),
                    full_properties=True,
                    full_tree=True,
                )
            )
