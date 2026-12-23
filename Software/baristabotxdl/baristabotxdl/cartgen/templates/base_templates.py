from ..constants import (
    FLOATING_FILTER_BOTTOM_SIDE_INPUT_TOP_HEIGHT_PER,
    SIDE_INPUT_TOP_ANGLE,
    SIDE_INPUT_TOP_DIAMETER,
    SIDE_INPUT_TOP_HEIGHT_PER,
    SIDE_OUTPUT_BOTTOM_ANGLE,
    SIDE_OUTPUT_BOTTOM_DIAMETER,
    SIDE_OUTPUT_BOTTOM_HEIGHT_PER,
    SIDE_OUTPUT_END_REACTOR_ANGLE,
    SIDE_OUTPUT_END_REACTOR_DIAMETER,
    SIDE_OUTPUT_END_REACTOR_HEIGHT_PER,
    VACUUM_INPUT_ANGLE,
    VACUUM_INPUT_DIAMETER,
    VACUUM_INPUT_HEIGHT_PER,
)


class ModuleTemplate:
    def __init__(self):
        self.module_type = ""
        self.properties = {}
        self.io_id = 0

    def __str__(self):
        description = f'{self.module_type}\n{"-" * len(self.module_type)}\n'
        for prop, value in self.properties.items():
            description += f"{prop:16} {value}\n"
        return description

    def _before_build(self):
        raise NotImplementedError

    def build(self):
        raise NotImplementedError

    def _after_build(self):
        raise NotImplementedError


class BaseReactorTemplate(ModuleTemplate):
    def __init__(self, name):
        super().__init__()
        self.properties = {
            "name": name,
            "minimum_volume": 0,
            "siphon": "DS",
            "minimum_volume_top": 0,
            "minimum_volume_bottom": 0,
            "height": 0,
            "product_bottom": False,
            "heated": False,
            "dry": False,
        }
        self.reactor = None
        self.top_inlet_id_i = 0

    def _get_vacuum_input_id(self):
        return f"vacuum_input_{self._chain_position}"

    def _get_side_output_id(self):
        return f"side_output_{self._chain_position}"

    def _get_side_input_id(self):
        return f"side_input_{self._chain_position}"

    def _get_end_output_id(self):
        return "end_output"

    def _get_top_inlet_id(self):
        inlet_id = f"top_inlet_{self._chain_position}_{self.top_inlet_id_i}"
        self.top_inlet_id_i += 1
        return inlet_id

    def _add_default_output_bottom(self):
        for out_name, out_obj in self.reactor.outputs.items():
            if out_name == "default":
                self.built_out_obj = out_obj
                return out_obj

    def _add_side_output_bottom(self):
        output_id = self._get_side_output_id()
        self.reactor.addOutputPercentage(
            output_id,
            SIDE_OUTPUT_BOTTOM_HEIGHT_PER,
            SIDE_OUTPUT_BOTTOM_ANGLE,
            SIDE_OUTPUT_BOTTOM_DIAMETER,
            external=False,
        )
        for out_name, out_obj in self.reactor.outputs.items():
            if out_name == output_id:
                self.built_out_obj = out_obj
                return out_obj

    def _add_side_input_top(self):
        input_id = self._get_side_input_id()
        self.reactor.addInputPercentage(
            name=input_id,
            height_per=SIDE_INPUT_TOP_HEIGHT_PER,
            angle=SIDE_INPUT_TOP_ANGLE,
            diameter=SIDE_INPUT_TOP_DIAMETER,
            external=False,
        )
        for inp_name, inp_obj in self.reactor.inputs.items():
            if inp_name == input_id:
                self.built_in_obj = inp_obj
                return inp_obj

    def _add_side_input_top_ff_reactor(self):
        input_id = self._get_side_input_id()
        self.reactor.addInputPercentageTop(
            name=input_id,
            height_per=SIDE_INPUT_TOP_HEIGHT_PER,
            angle=SIDE_INPUT_TOP_ANGLE,
            diameter=SIDE_INPUT_TOP_DIAMETER,
            external=False,
        )
        for inp_name, inp_obj in self.reactor.inputs.items():
            if inp_name == input_id:
                self.built_in_obj = inp_obj
                return inp_obj

    def _add_side_input_bottom_ff_reactor(self):
        input_id = self._get_side_input_id()
        self.reactor.addInputPercentageBottom(
            name=input_id,
            height_per=FLOATING_FILTER_BOTTOM_SIDE_INPUT_TOP_HEIGHT_PER,
            angle=SIDE_INPUT_TOP_ANGLE,
            diameter=SIDE_INPUT_TOP_DIAMETER,
            external=False,
        )
        for inp_name, inp_obj in self.reactor.inputs.items():
            if inp_name == input_id:
                self.built_in_obj = inp_obj
                return inp_obj

    def _add_side_output_bottom_ff_reactor(self):
        output_id = self._get_side_output_id()
        self.reactor.addOutputPercentageBottom(
            output_id,
            SIDE_OUTPUT_BOTTOM_HEIGHT_PER,
            SIDE_OUTPUT_BOTTOM_ANGLE,
            SIDE_OUTPUT_BOTTOM_DIAMETER,
            external=False,
        )
        for out_name, out_obj in self.reactor.outputs.items():
            if out_name == output_id:
                self.built_out_obj = out_obj
                return out_obj

    def _add_side_output_top_ff_reactor(self):
        output_id = self._get_side_output_id()
        self.reactor.addOutputPercentageTop(
            output_id,
            SIDE_OUTPUT_BOTTOM_HEIGHT_PER,
            SIDE_OUTPUT_BOTTOM_ANGLE,
            SIDE_OUTPUT_BOTTOM_DIAMETER,
            external=False,
        )
        for out_name, out_obj in self.reactor.outputs.items():
            if out_name == output_id:
                self.built_out_obj = out_obj
                return out_obj

    def _add_vacuum_inlet(self):
        input_id = self._get_vacuum_input_id()
        self.reactor.addInputPercentage(
            name=input_id,
            height_per=VACUUM_INPUT_HEIGHT_PER,
            angle=VACUUM_INPUT_ANGLE,
            diameter=VACUUM_INPUT_DIAMETER,
            external=True,
        )

    def _add_end_output_bottom(self):
        output_id = self._get_end_output_id()
        self.reactor.addOutputPercentage(
            name=output_id,
            height_per=SIDE_OUTPUT_END_REACTOR_HEIGHT_PER,
            angle=SIDE_OUTPUT_END_REACTOR_ANGLE,
            diameter=SIDE_OUTPUT_END_REACTOR_DIAMETER,
            external=True,
        )

    def _add_top_inlet(self):
        for _ in range(3):
            # Get id for the inlet
            input_id = self._get_top_inlet_id()
            # Add inlets
            self.reactor.addLuerTopInlet(input_id)
            # Automatic place of inlites
            self.reactor.autoPlaceTopInlets()

    @property
    def name(self):
        return self.properties["name"]

    @name.setter
    def name(self, name):
        self.properties["name"] = name

    @property
    def minimum_volume(self):
        return self.properties["minimum_volume"]

    @minimum_volume.setter
    def minimum_volume(self, min_volume):
        self.properties["minimum_volume"] = min_volume

    @property
    def minimum_volume_bottom(self):
        return self.properties["minimum_volume_bottom"]

    @minimum_volume_bottom.setter
    def minimum_volume_bottom(self, min_volume_bottom):
        self.properties["minimum_volume_bottom"] = min_volume_bottom

    @property
    def minimum_volume_top(self):
        return self.properties["minimum_volume_top"]

    @minimum_volume_top.setter
    def minimum_volume_top(self, min_volume_top):
        self.properties["minimum_volume_top"] = min_volume_top

    @property
    def heated(self):
        return self.properties["heated"]

    @heated.setter
    def heated(self, heated):
        self.properties["heated"] = heated

    @property
    def product_bottom(self):
        return self.properties["product_bottom"]

    @product_bottom.setter
    def product_bottom(self, product_bottom):
        self.properties["product_bottom"] = product_bottom

    @property
    def dry(self):
        return self.properties["dry"]

    @dry.setter
    def dry(self, dry):
        self.properties["dry"] = dry
