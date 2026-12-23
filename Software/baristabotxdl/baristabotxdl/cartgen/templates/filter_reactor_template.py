from ccad import FilterReactorCAD

from ..constants import (
    EXCESS_VOLUME_FACTOR,
    FILTER_REACTOR_DEF_OUT_ANGLE,
    FILTER_REACTOR_FILTER_DIAMETER,
    FILTER_REACTOR_FILTER_HEIGHT,
)
from .base_templates import BaseReactorTemplate


class FilterReactorTemplate(BaseReactorTemplate):
    def __init__(self, name):
        super().__init__(name)
        self.module_type = "Filter Reactor"

        self.built_obj = None
        self.built_out_obj = None
        self.built_in_obj = None

    def _clean_up_properties(self):
        """Clean properties depending on cartridge."""
        # Minimum volume for the module
        if self.minimum_volume <= 17:
            self.minimum_volume = 25

        # Remove FFR properties
        self.properties.pop("minimum_volume_top", None)
        self.properties.pop("minimum_volume_bottom", None)
        self.properties.pop("product_bottom", None)

        # If Dry step is True for this cartridge, make an open top
        if self.dry:
            self.properties.update(
                {
                    "type_top": FilterReactorCAD.T_4_QUA_INCH,
                    "type_bottom": FilterReactorCAD.B_ROUND_IN_O,
                }
            )
        else:
            self.properties.update(
                {
                    "type_top": FilterReactorCAD.T_CUSTOM,
                    "type_bottom": FilterReactorCAD.B_ROUND_IN_O,
                }
            )

    def _before_build(self):
        """Compute additional properties from the current properties."""
        if self.heated:
            self.connector_type = "DS"
        else:
            self.connector_type = "S"

    def build(self, chain_position, chain_length, scale=None):
        """Return ReactorCAD object based on details in self."""
        # Reset reactor
        self.reactor = None

        # Clean up properties for new volumes
        self._clean_up_properties()

        # Set up variables
        self._chain_position = chain_position
        self._chain_length = chain_length

        # Pick a siphon
        self._before_build()

        # if not scale procedure
        if not scale:
            # Build reactor
            self.reactor = FilterReactorCAD(
                volume=self.minimum_volume * EXCESS_VOLUME_FACTOR,
                type_top=self.type_top,
                type_bottom=self.type_bottom,
                d_filter=FILTER_REACTOR_FILTER_DIAMETER,
                h_filter=FILTER_REACTOR_FILTER_HEIGHT,
                def_out_angle=FILTER_REACTOR_DEF_OUT_ANGLE,
            )
        else:
            new_volume = self.minimum_volume * scale * EXCESS_VOLUME_FACTOR

            # Update properties with new scale
            self.properties.update(
                {"minimum_volume": self.minimum_volume * float(scale)}
            )

            # Build reactor
            self.reactor = FilterReactorCAD(
                volume=new_volume,
                type_top=self.type_top,
                type_bottom=self.type_bottom,
                d_filter=FILTER_REACTOR_FILTER_DIAMETER,
                h_filter=FILTER_REACTOR_FILTER_HEIGHT,
                def_out_angle=FILTER_REACTOR_DEF_OUT_ANGLE,
            )

        # Get r and h from the reactor
        radius = self.reactor.infos["r"]
        height = self.reactor.infos["height"]

        # Calculatio ratio
        ratio = height / (2 * radius)

        # Instantiate answer
        answer = None

        # Check smaller ratio
        if ratio < 0.8:
            while answer not in ["r", "c", "s"]:
                input_msg = "Reactor might be too small "
                input_msg += " Decrease radius (r), scale up (s)?"
                input_msg += " or continue (c)? "
                answer = input(input_msg)
            # If decrease radius
            if answer == "r":
                pass
            # If increase volume
            if answer == "v":
                pass

        # Check bigger ratio
        if height >= 140:
            while answer not in ["r", "c", "s"]:
                input_msg = "Reactor might be too big"
                input_msg += " Expand body (r), scale down reaction (s)?"
                input_msg += " or continue (c)? "
                answer = input(input_msg)
            # If increase radius
            if answer == "r":
                pass
            # If decrease volume
            if answer == "s":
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

        # Add inputs/outputs
        self._after_build()

        return self.reactor, scale

    def _after_build(self):
        """Clean up cartridge for Baristabot."""
        # If not open cap, add top inlets
        if not self.dry:
            self._add_top_inlet()

        # Add output for siphon
        self._add_default_output_bottom()

        # Add side input for siphon, except in the 1st module
        if self._chain_position != 0:
            self._add_side_input_top()

        self.built_obj = self.reactor

    @property
    def type_top(self):
        return self.properties["type_top"]

    @type_top.setter
    def type_top(self, type_top):
        self.properties["type_top"] = type_top

    @property
    def type_bottom(self):
        return self.properties["type_bottom"]

    @type_bottom.setter
    def type_bottom(self, type_bottom):
        self.properties["type_bottom"] = type_bottom
