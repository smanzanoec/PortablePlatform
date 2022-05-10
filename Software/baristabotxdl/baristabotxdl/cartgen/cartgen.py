###########################
### Cartridge Generator ###
###########################

"""
Description: Script to automatically generate reaction cartridges (in STL form) given a XDL file.
"""

import os
from ccad.assembly import Assembly
from ccad import (Assembly, ReactorCAD, FilterReactorCAD, FloatingFilterReactorCAD, TubeConnectorCAD,
                    SiphonCAD, DoubleSiphonCAD)
from xdl import XDL
from baristabotxdl.steps import *
from baristabotxdl.steps.steps_synthesis.separate import SeparateReactionware
from .constants import SOLVENTS_AQUEOUS, SOLVENTS_ORGANIC
from .utils import add_vacuum_inlet_to_reactor
from .templates import (
    ReactorTemplate,
    FilterReactorTemplate,
    FloatingFilterTemplate,
)

class CartridgeGenerator(object):
    """
    Class to generate cartridge and usage instructions for given XDL procedure.

    Public attributes:
        ass
        instructions

    Public methods:
        print_instructions
        print_templates
        save_stl
        save_scad
        save_ccad
        save_instructions
    """
    def __init__(self, xdl_obj):
        self._xdl = xdl_obj
        self.instructions = []
        self.io_id = 0
        self._chain = []
        self._current_vessel = None
        self._heavy_solvent = False
        self.reset_volume = None
        self._minimum_volume_organic = 0
        self._minimum_volume_aqueous = 0
        self._templates = {}
        # self._generate_templates()
        # self._build()

    ### Get all info from XDL ###

    def _generate_templates(self):
        """
        Go through XDL steps and generate ReactorTemplate objects accordingly.
        """
        for step in self._xdl.steps:
            if type(step) == Add:
                self._handle_add_step(step)
            elif type(step) == Evaporate:
                self._handle_evaporate_step(step)
            elif type(step) == Dissolve:
                self._handle_dissolve_step(step)
            elif type(step) == Filter:
                self._handle_filter_step(step)
            elif type(step) == SeparateReactionware :
                self._handle_separate_step(step)
            elif type(step) == HeatChill or type(step) == HeatChillToTemp:
                self._handle_heatchill_step(step)
            elif type(step) == Dry:
                self._handle_dry_step(step)
            elif type(step) == Recrystallize:
                self._handle_recrystallize_step(step)
            elif type(step) == Transfer:
                self._handle_transfer_step(step)
        return self._templates
    
    def _get_vessel(self, vessel_name):
        """
        Always returns ReactorTemplate object.

        If vessel_name not in _templates, a new ReactorTemplate object is made and added to _templates.
        If vessel_name is in _templates the ReactorTemplate object from _templates is returned.
        """
        vessel = None
        if vessel_name in self._templates:
            if vessel_name == "collector":
                self._chain.append(self._chain.pop(self._chain.index('collector')))
            return self._templates[vessel_name]
        else:
            if vessel_name.startswith('reactor'):
                vessel = ReactorTemplate(vessel_name)
                self._templates[vessel_name] = vessel
            elif vessel_name.startswith('collector'):
                vessel = ReactorTemplate(vessel_name)
                self._templates[vessel_name] = vessel
            elif vessel_name.startswith('filter'):
                vessel = FilterReactorTemplate(vessel_name)
                self._templates[vessel_name] = vessel
            elif vessel_name.startswith('floating_filter'):
                vessel = FloatingFilterTemplate(vessel_name)
                self._templates[vessel_name] = vessel
            self._chain.append(vessel_name)
        return vessel

    def _handle_add_step(self, add_step):
        """
        Update templates/instructions with given Add step object.
        
        Actions:
            * Add instruction.
            * current_vessel volume incremented by volume of reagent added.
        """

        # For the first steps of XDL, make this vessel the current-vessel
        if not self._current_vessel:
            self._current_vessel = self._get_vessel(add_step.vessel)
        
        # Add the volume to volume property
        if add_step.volume:
            # Check is volume was reset by filter/wash step
            if not self.reset_volume:
                self._current_vessel.minimum_volume += add_step.volume
                self._add_instruction(f'Add {add_step.volume} mL of {add_step.reagent}' \
                    + f' at {add_step.dispense_speed} ml/min to {self._current_vessel.name}.')
            else:
                if self.reset_volume > add_step.volume:
                    pass
                else:
                    self._current_vessel.minimum_volume += add_step.volume
        
        # For now add the mass to volume property
        else:
            self._current_vessel.minimum_volume += add_step.mass
            self._add_instruction(f'Add {add_step.mass} mL of {add_step.reagent} to {add_step.vessel}')

        # Classify solvents as organic or aqueous for future separations/extractions
        if any(ele in add_step.reagent.split(" ") for ele in SOLVENTS_AQUEOUS):
            if add_step.volume:
                self._minimum_volume_aqueous += add_step.volume
            else:
                self._minimum_volume_aqueous += add_step.mass
        if any(ele in add_step.reagent.split(" ") for ele in SOLVENTS_ORGANIC):
            self._minimum_volume_organic += add_step.volume

    def _handle_evaporate_step(self, evaporate_step):
        """
        Update templates/instructions with given Evaporation step object.
        Actions:
            * Add instruction.
            * Resets volume for organic solvents.
        """
        # For the first steps of XDL, make this vessel the current-vessel
        # if not self._current_vessel:
        #     self._current_vessel = self._get_vessel(evaporate_step.rotavap_name)

        if not evaporate_step.rotavap_name in self._templates:
            self._templates[evaporate_step.rotavap_name] = self._templates["collector"]
            self._templates[evaporate_step.rotavap_name].name = evaporate_step.rotavap_name
            del self._templates["collector"]
            for cart, i in enumerate(self._chain):
                if i == "collector":
                    self._chain[cart] = evaporate_step.rotavap_name
            self._current_vessel = self._get_vessel(evaporate_step.rotavap_name)
        
        self._add_instruction(f'Evaporate {evaporate_step.solvent} from {evaporate_step.rotavap_name} vessel')
        
        # Most likely all the organic solvents where evaporated (e.g DCM, ether), so reset the organic volume
        self._minimum_volume_organic = 0

        #If evaporate is the last step of XDL, then raise dry flag for open reactionware
        if self._xdl.steps[-1] == evaporate_step:
            self._current_vessel.dry = True

    def _handle_heatchill_step(self, heatchill_step):
        """
        Update templates/instructions with given Reflux step object.
        Actions:
            * Add instruction.
            * Set current_vessel heated flag to True (converts all connectors to double siphons at template build).
        """
        self._add_instruction(f'Heat {self._current_vessel.name} to {heatchill_step.temp} °C')
        
        # This is too add DS or just a S, but since everything is heated for now all of them are DS
        self._current_vessel.heated = True

    def _handle_filter_step(self, filter_step):
        """
        Update templates/instructions with given Filter step object.
        Actions:
            * Add instruction to push contents of current_vessel to new FilterReactor.
            * Append FilterReactor to chain and set it as current_vessel.
            * Appends CollectorReactor
        """
        vessel = self._get_vessel(filter_step.filter_vessel)
        # Add a second vessel for collection of the filtrate
        vessel_2 = self._get_vessel("collector")
                
        # Add volumes for both vessels
        vessel.minimum_volume = self._current_vessel.minimum_volume
        vessel_2.minimum_volume = self._current_vessel.minimum_volume

        # Reset volume
        self.reset_volume = vessel.minimum_volume

        self._add_instruction(f'Filter contents of {self._current_vessel.name}.')
        
        # Make the filter reactionware as the current vessel
        self._current_vessel = vessel

    def _handle_dissolve_step(self, dissolve_step):
        """
        Update templates/instructions with given Dissolve step object.
        Actions:
            * Add instruction.
            * Classifies solvents.
        """
        # For the first steps of XDL, make this vessel the current-vessel
        if not self._current_vessel:
            self._current_vessel = self._get_vessel(dissolve_step.vessel)
        self._add_instruction(f'Dissolve contents in {self._current_vessel.name} with' \
            + f'{dissolve_step.volume} mL of {dissolve_step.solvent}.')
        
        # Might need to get rid of this if evaporation step handles this
        if self._current_vessel.minimum_volume < dissolve_step.volume:
            self._current_vessel.minimum_volume = dissolve_step.volume

        # Classify solvents as organic or aqueous for future separations/extractions
        if any(ele in dissolve_step.solvent.split(" ") for ele in SOLVENTS_ORGANIC):
            self._minimum_volume_organic += dissolve_step.volume
        if any(ele in dissolve_step.solvent.split(" ") for ele in SOLVENTS_AQUEOUS):
            self._minimum_volume_aqueous += dissolve_step.volume

    def _handle_separate_step(self, separate_step):
        """
        Update templates/instructions with given Separate step object.
        Actions:
            * Add instruction.
            * Creates floating filter reactionare and the reactionware after this.
        """
        # vessel is the floating_filter reactionware
        vessel = self._get_vessel(separate_step.separation_vessel)
        
        # vessel_2 is the vessel after floating_filter, defined from the name of "to_vessel"
        vessel_2 = self._get_vessel(separate_step.to_vessel)

        # For separations using DCM
        if separate_step.product_phase == 'bottom':
            vessel.product_phase = True
            # If reaction/dissolve step was done in DCM and will be extracted with aqueous solutions
            if any(ele in separate_step.solvent.split(" ") for ele in SOLVENTS_ORGANIC):
                vessel.minimum_volume_bottom += separate_step.solvent_volume*separate_step.repeats
                vessel.minimum_volume_bottom += self._minimum_volume_organic

                vessel.minimum_volume_top += self._minimum_volume_aqueous
            
            # If reaction/dissolve step was done in aqueous solutions and will be extracted with DCM
            if any(ele in separate_step.solvent.split(" ") for ele in SOLVENTS_AQUEOUS):
                # vessel.minimum_volume_bottom += self._current_vessel.minimum_volume
                vessel.minimum_volume_bottom += self._minimum_volume_organic

                vessel.minimum_volume_top += self._minimum_volume_aqueous
                vessel.minimum_volume_top += separate_step.solvent_volume*separate_step.repeats

                #If XDL offers to small of volume for the type of top, make sure volume is at least 15 mL
                if vessel.minimum_volume_top < 13:
                    vessel.minimum_volume_top = 15
        
        # For separations using ether, toluene, ethyl acetate
        else:
            if any(ele in separate_step.solvent.split(" ") for ele in SOLVENTS_AQUEOUS):
                # Get bottom volume with the number of separations
                vessel.minimum_volume_bottom += separate_step.solvent_volume * separate_step.repeats
                # Add it to organic volume
                vessel.minimum_volume_top += self._minimum_volume_organic
                # Get aqueous volume
                vessel.minimum_volume_bottom += self._minimum_volume_aqueous

        vessel_2.minimum_volume += self._minimum_volume_organic
        
        #Set as currrent vessel "to_vessel", after the floating filter reactionware
        self._current_vessel = vessel_2
        
        self._add_instruction(f'Separate contents in {separate_step.from_vessel} with {separate_step.solvent_volume} mL ' \
            + f'of {separate_step.solvent} and transfer to {separate_step.to_vessel} through {separate_step.separation_vessel}')

    def _handle_dry_step(self, dry_step):
        """
        Update templates/instructions with given Dry step object.
        Actions:
            * Add instruction.
            * Set dry flag to True on current vessel.
        """
        self._add_instruction(f'Dry contents on {self._current_vessel.name} for {dry_step.time}')
        
        # Flag that determines if the top will be open or close
        self._current_vessel.dry = True

    def _handle_recrystallize_step(self, recrystallize_step):
        """
        Update templates/instructions with given recrystallize step object.
        Actions:
            * Add instruction.
            * Add volumes.
        """
        self._add_instruction(f'Recrystallize in {self._current_vessel.name} using {recrystallize_step.solvent}' \
            + f'at {recrystallize_step.crystallize_temp}')
        
        self._current_vessel.minimum_volume += recrystallize_step.solvent_volume 
        
    
    def _handle_transfer_step(self, transfer_step):
        """
        Update templates/instructions with given transfer step object.
        Actions:
            * Add instruction.
            * Create a new vessel after transfer
        """
        
        vessel = self._get_vessel(transfer_step.to_vessel)
        vessel.minimum_volume = self._current_vessel.minimum_volume
        self._current_vessel = vessel
        self._add_instruction(f'Transfer contents from {transfer_step.from_vessel} to {self._current_vessel.name}')


    def _add_instruction(self, instruction):
        """Add given instruction str to instruction list."""
        self.instructions.append(instruction)


    #######################
    ### Create Assembly ###
    #######################


    def _build(self, xdl_obj, scale=None):
        """
        Convert templates into ReactorCAD objects and add to Assembly object,
        with correct I/Os and connectors.
        """
        
        # Instantiate assembly, automatic angles off for linear assembly
        self.ass = Assembly(automatic_angles=False)

        # For each vessel append module in the right order
        for i, vessel_template_name in enumerate(self._chain):
            # Get vessel
            vessel_template = self._templates[vessel_template_name]
            # Build reactor
            module, scale = vessel_template.build(i, len(self._chain),scale)
            # Append module to monolith
            self.ass.appendModule(module)
        
        # Refresh assembly
        self.ass.refresh()

        # Add conectors, i.e. siphons
        self._build_connectors()

        # If procedure was scaled, save a new xdl file
        if scale:
            XDL.save(xdl_obj, save_file= "-scaled procedure.xdl")
        

    def _build_connectors(self):
        """
        Adds siphon tubing in between modules       
        """
        in_template = None
        # Reactor object with input IO
        in_obj = None
        # Input IO object
        in_io_obj = None 
        
        out_template = None
        # Reactor object with output IO
        out_obj = None
        # Output IO object
        out_io_obj = None 
        
        # Add connectors if the monolith is more than 1 cartrdige
        if len(self._chain) > 1:
            for i, vessel_template_name in enumerate(self._chain):
                vessel_template = self._templates[vessel_template_name]
                # For the first cartridge identify output object from module
                if i == 0:
                    out_template = vessel_template
                    out_obj = vessel_template.built_obj
                    out_io_obj = vessel_template.built_out_obj

                # For the last cartiridge identify the input object
                elif i == len(self._chain) - 1:
                    in_template = vessel_template
                    in_obj = vessel_template.built_obj
                    in_io_obj = vessel_template.built_in_obj
                    self.append_connector(
                        out_template, out_obj, out_io_obj, in_template, in_obj, in_io_obj
                    )

                # Middle cartridges connect input with previous output
                else:
                    in_template = vessel_template
                    in_obj = vessel_template.built_obj
                    in_io_obj = vessel_template.built_in_obj
                    self.append_connector(
                        out_template, out_obj, out_io_obj, in_template, in_obj, in_io_obj
                    )
                    # Refresh output object
                    out_template = vessel_template
                    out_obj = vessel_template.built_obj
                    out_io_obj = vessel_template.built_out_obj
        self.ass.refresh()

    def append_connector(self,out_template, out_obj, out_io_obj, in_template, in_obj, in_io_obj):
        """Appends siphons connectors"""
       
        # All connectioons are DS for now
        self.ass.appendModule(
            DoubleSiphonCAD(out_obj,
                            out_io_obj,
                            in_obj,
                            in_io_obj))


    ##############
    ### Output ###
    ##############

    def print_instructions(self):
        """Print all instructions in order."""
        for i, instruction in enumerate(self.instructions):
            print(f'{i + 1}. {instruction}')

    def print_templates(self):
        """Print all templates."""
        for template in list(self._templates.values()):
            print(f'{template}\n')

    def save_stl(self, xdl_file, hd=False):
        """Save .stl file to given file."""
        # Select resolution
        if hd:
            self.ass.switchToHD()
        else:
            self.ass.switchToLD()
         
        # Preapares scad files
        self.ass.prepareRenderSTLs()
        
        # Prepares STL files
        for f in os.listdir(self.ass.renders_dir):
            if f.endswith('scad') and 'to_render' in f:
                self.ass.renderSTL(f)
        
        # Merge STL files
        self.ass.mergeSTLs(xdl_file)
        
    def save_instructions(self, save_file):
        """Save instructions to given file."""
        with open(save_file, 'w') as fileobj:
            fileobj.write('Instructions\n------------\n')
            for i, instruction in enumerate(self.instructions):
                fileobj.write(f'{i + 1}. {instruction}')

    def save_ccad(self, xdl_file):
        """Saves ccad and scad files"""
        # Gets directory/folder name
        self.ass.renders_dir =  os.path.join(os.path.dirname(xdl_file), xdl_file.split(".")[0])
        # Creates folder to save all files
        os.makedirs(self.ass.renders_dir, exist_ok=True)
        # Save scad file
        self.ass.saveProject(os.path.join(self.ass.renders_dir,f"{xdl_file}.scad"))
        # Saves ccad file
        self.ass.saveProject(os.path.join(self.ass.renders_dir,f"{xdl_file}.ccad"))
