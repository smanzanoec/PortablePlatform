from ccad import FloatingFilterReactorCAD

from ..constants import (
    EXCESS_VOLUME_FACTOR,
    FLOATING_FILTER_REACTOR_DEF_OUT_ANGLE,
    FLOATING_FILTER_REACTOR_FILTER_DIAMETER,
    FLOATING_FILTER_REACTOR_FILTER_HEIGHT,
)
from .base_templates import BaseReactorTemplate


class FloatingFilterTemplate(BaseReactorTemplate):
    def __init__(self, name):
        super().__init__(name)
        self.module_type = "Floating Filter"
        self.built_obj = None
        self.built_out_obj = None
        self.built_in_obj = None

    def _clean_up_properties(self):
        """Clean properties depending on cartridge."""
        # Cartridge is too small, This avois errors
        # with inputs/outputs
        if self.minimum_volume_top <= 13:
            self.minimum_volume_top = 20

        # Remove properties unrelated to this module
        self.properties.pop("minimum_volume", None)

        # Change top/bottom types depending where the product is
        if self.product_bottom:
            self.properties.update(
                {
                    "type_top": FloatingFilterReactorCAD.T_CUSTOM,
                    "type_bottom": FloatingFilterReactorCAD.B_ROUND_IN_O,
                }
            )
        else:
            self.properties.update(
                {
                    "type_top": FloatingFilterReactorCAD.T_CUSTOM,
                    "type_bottom": FloatingFilterReactorCAD.B_FLAT,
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

        # Set up variables
        self._chain_position = chain_position
        self._chain_length = chain_length

        # Clean up properties for new volumes
        self._clean_up_properties()

        # Pick a siphon
        self._before_build()

        if not scale:
            # Build the reactor
            self.reactor = FloatingFilterReactorCAD(
                volume_bottom=self.minimum_volume_bottom * EXCESS_VOLUME_FACTOR,
                volume_top=self.minimum_volume_top * EXCESS_VOLUME_FACTOR,
                type_top=self.type_top,
                type_bottom=self.type_bottom,
                d_filter=FLOATING_FILTER_REACTOR_FILTER_DIAMETER,
                h_filter=FLOATING_FILTER_REACTOR_FILTER_HEIGHT,
                def_out_angle=FLOATING_FILTER_REACTOR_DEF_OUT_ANGLE,
            )
        else:
            # New scaled volume
            new_volume_bottom = (
                self.minimum_volume_bottom * EXCESS_VOLUME_FACTOR * scale
            )
            new_volume_top = self.minimum_volume_top * EXCESS_VOLUME_FACTOR * scale

            # Update properties with new scale
            self.properties.update(
                {
                    "minimum_volume_top": self.minimum_volume_top * float(scale),
                    "minimum_volume_bottom": self.minimum_volume_bottom * float(scale),
                }
            )

            # Build the reactor with the new scale
            self.reactor = FloatingFilterReactorCAD(
                volume_bottom=new_volume_top,
                volume_top=new_volume_bottom,
                type_top=self.type_top,
                type_bottom=self.type_bottom,
                d_filter=FLOATING_FILTER_REACTOR_FILTER_DIAMETER,
                h_filter=FLOATING_FILTER_REACTOR_FILTER_HEIGHT,
                def_out_angle=FLOATING_FILTER_REACTOR_DEF_OUT_ANGLE,
            )

        print(self.reactor.infos)
        # Add inputs/outputs
        self._after_build()

        return self.reactor, scale

    def _after_build(self):
        """Adds al the neccesary inlets and outlets."""
        # Add top inlets
        self._add_top_inlet()

        # Middle reactor in chain
        if self.product_bottom:
            self._add_side_input_top_ff_reactor()
            self._add_default_output_bottom()
        else:
            self._add_side_input_bottom_ff_reactor()
            self._add_side_output_top_ff_reactor()

        # Reactor object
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
