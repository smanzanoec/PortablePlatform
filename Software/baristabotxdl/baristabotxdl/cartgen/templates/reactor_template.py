from ..constants import *
from .base_templates import BaseReactorTemplate
from ccad import ReactorCAD

class ReactorTemplate(BaseReactorTemplate):

    def __init__(self, name):
        super().__init__(name)
        self.module_type = 'Reactor'
        self.built_obj = None
        self.built_out_obj = None
        self.built_in_obj = None

    def _clean_up_properties(self):
        """
        Clean properties depending on cartridge
        """
        
        # Cartridge is too small, This avois errors
        # with inputs/outputs
        if self.minimum_volume <= 17:
            self.minimum_volume = 25

        # Remove properties not realted to this module
        self.properties.pop('minimum_volume_top', None)
        self.properties.pop('minimum_volume_bottom', None)
        self.properties.pop('product_bottom', None)
        
        # If drying cartrdige, change to open top
        if self.dry:
            self.properties.update({
                'type_top': ReactorCAD.T_4_QUA_INCH,
                'type_bottom': ReactorCAD.B_ROUND_IN_O,
            })
        
        # else use the T_CUSTOM option
        else:
            self.properties.update({
                'type_top': ReactorCAD.T_CUSTOM,
                'type_bottom': ReactorCAD.B_ROUND_IN_O,
            })
    
    def _before_build(self):
        """
        Compute additional properties from the current properties.
        """
        # If heated double siphon
        if self.heated:
            self.connector_type = 'DS'
        
        # else single siphon
        else:
            self.connector_type = 'S'

    def build(self, chain_position, chain_length, scale=None):
        """Return ReactorCAD object based on details in self."""
        # Reset reactor
        self.reactor = None
        
        # Clean up properties for new volumes
        self._clean_up_properties()

        # Set up variables
        self._chain_position = chain_position
        self._chain_length = chain_length
        
        # If not scaled procedure
        if not scale:
            # End reactor in chain.
            if self._chain_position == self._chain_length - 1:
                # Pick a siphon
                self._before_build()
                
                # Create reactor
                self.reactor = ReactorCAD(
                    volume=self.minimum_volume * EXCESS_VOLUME_FACTOR,
                    type_top=self.type_top,
                    type_bottom=ReactorCAD.B_ROUND,
                    def_out_angle=REACTOR_DEF_OUT_ANGLE
                )
            else:
                # pick a siphon
                self._before_build()
                # Create reactor
                self.reactor = ReactorCAD(
                    volume=self.minimum_volume * EXCESS_VOLUME_FACTOR,
                    type_top=self.type_top,
                    type_bottom=self.type_bottom,
                    def_out_angle=REACTOR_DEF_OUT_ANGLE
                )
        
        # If a reactor was already scaled down/up, use the same scale
        else:
            # New scaled volume
            new_volume = (self.minimum_volume * EXCESS_VOLUME_FACTOR * scale)
            
            # Update properties with new scale
            self.properties.update({
                'minimum_volume': self.minimum_volume * float(scale)
            })
            
            # End reactor in chain.
            if self._chain_position == self._chain_length - 1:
                # pick a siphon
                self._before_build()
                # Create reactor
                self.reactor = ReactorCAD(
                    volume=new_volume,
                    type_top=self.type_top,
                    type_bottom=ReactorCAD.B_ROUND,
                    def_out_angle=REACTOR_DEF_OUT_ANGLE
                )
            else:
                # pick a siphon
                self._before_build()
                # Create reactor
                self.reactor = ReactorCAD(
                    volume=new_volume,
                    type_top=self.type_top,
                    type_bottom=self.type_bottom,
                    def_out_angle=REACTOR_DEF_OUT_ANGLE
                )

        # Get r and h from the reactor
        radius = self.reactor.infos['r']
        height = self.reactor.infos['height']

        # Calculatio ratio
        ratio = height / (2 * radius)
        
        # Instantiate answer
        answer = None
        
        # Check smaller ratio
        if ratio < 0.8:
            while answer not in ['r','c','s']:
                input_msg = "Reactor might be too small "
                input_msg += " Decrease radius (r), scale up (s)?"
                input_msg += " or continue (c)? "
                answer = input(input_msg)
            # If decrease radius
            if answer == 'r':
                pass
            # If increase volume
            if answer == 'v':
                pass

        # Check bigger ratio
        if height >= 140:
            while answer not in ['r','c','s']:
                input_msg = "Reactor might be too big"
                input_msg += " Expand body (r), scale down reaction (s)?"
                input_msg += " or continue (c)? "
                answer = input(input_msg)
            # If increase radius
            if answer == 'r':
                pass
            # If decrease volume
            if answer == 's':
                while True:
                    # Ask for the new scale
                    try:
                        input_msg = f"Current volume if {self.minimum_volume}\n"
                        input_msg += "What is the new scale? "
                        scale = float(input(input_msg))
                    # Ask for a float input
                    except ValueError:
                        print("Please enter a number.")
                        continue
                    # If float, exit the loop
                    else:
                        break
                
                return self.build(chain_position, chain_length, scale=scale)

        # Add inputs and outputs
        self._after_build()

        return self.reactor, scale

    def _after_build(self):
        """
        Adds al the neccesary inlets and outlets
        """
        # If not drying, closed top
        if not self.dry:
            self._add_top_inlet()
        
        # Bottom output
        self._add_default_output_bottom()
      
        # Side output
        if self._chain_position != 0:
            self._add_side_input_top()

        self.built_obj = self.reactor

   
    @property
    def type_top(self):
        return self.properties['type_top']

    @type_top.setter
    def type_top(self, val):
        self.properties['type_top'] = val

    @property
    def type_bottom(self):
        return self.properties['type_bottom']

    @type_bottom.setter
    def type_bottom(self, val):
        self.properties['type_bottom'] = val
