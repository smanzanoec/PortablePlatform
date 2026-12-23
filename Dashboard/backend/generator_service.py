import copy
import json
import xml.etree.ElementTree as ET
from xml.dom import minidom

from . import config

# Base Graph Template (Static Hardware)
# Extracted from rilmenidine12.json, removing dynamic reagents
BASE_GRAPH_TEMPLATE = {
  "nodes": [
    { "id": "tricont_0", "type": "pump", "x": 600, "y": 120, "internalId": 0, "label": "tricont_0", "switch_address": 0, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_0", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_1", "type": "pump", "x": 480, "y": 120, "internalId": 1, "label": "tricont_1", "switch_address": 1, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_1", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_2", "type": "pump", "x": 360, "y": 120, "internalId": 2, "label": "tricont_2", "switch_address": 2, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_2", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_3", "type": "pump", "x": 240, "y": 120, "internalId": 3, "label": "tricont_3", "switch_address": 3, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_3", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_7", "type": "pump", "x": 240, "y": 440, "internalId": 4, "label": "tricont_7", "switch_address": 7, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_7", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_6", "type": "pump", "x": 360, "y": 440, "internalId": 5, "label": "tricont_6", "switch_address": 6, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_6", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_5", "type": "pump", "x": 480, "y": 440, "internalId": 6, "label": "tricont_5", "switch_address": 5, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_5", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "tricont_4", "type": "pump", "x": 600, "y": 440, "internalId": 7, "label": "tricont_4", "switch_address": 4, "port": 5000, "connection_mode": "tcpip", "class": "ChemputerTricontC3000", "name": "tricont_4", "address": "192.168.1.81", "max_volume": 12.5, "current_volume": 0 },
    { "id": "collector", "type": "reactor", "x": 560, "y": 280, "internalId": 22, "label": "collector", "sensor": True, "class": "ReactionwareGlassReactor", "name": "collector", "current_volume": 0, "max_volume": 40, "necks": 1, "can_filter": False },
    { "id": "Manifold", "type": "pneumatic_controller", "x": 480, "y": 200, "internalId": 24, "label": "Manifold", "port": 5000, "connection_mode": "tcpip", "class": "BaristaBotPneumaticController", "name": "Manifold", "address": "192.168.1.80" },
    { "id": "waste_2", "type": "waste", "x": 760, "y": 360, "internalId": 29, "label": "waste_2", "class": "ChemputerWaste", "name": "waste_2", "current_volume": 0, "max_volume": 1000, "necks": 1, "can_filter": False },
    { "id": "filter_2", "type": "reactor", "x": 480, "y": 280, "internalId": 26, "label": "filter_2", "can_filter": True, "class": "ReactionwareGlassFilter", "name": "filter_2", "current_volume": 7, "max_volume": 40, "necks": 1 },
    { "id": "filter", "type": "reactor", "x": 400, "y": 280, "internalId": 35, "label": "filter", "class": "ReactionwareGlassFilter", "name": "filter", "current_volume": 0, "max_volume": 40, "necks": 1, "can_filter": True },
    { "id": "waste", "type": "waste", "x": 760, "y": 200, "internalId": 67, "label": "waste", "class": "ChemputerWaste", "name": "waste", "current_volume": 0, "max_volume": 1000, "necks": 1, "can_filter": False },
    { "id": "Trap", "type": "waste", "x": 720, "y": 440, "internalId": 69, "label": "Trap", "class": "ChemputerWaste", "name": "Trap", "current_volume": 0, "max_volume": 50, "necks": 1, "can_filter": False },
    { "id": "separator", "type": "separator", "x": 600, "y": 0, "internalId": 36, "label": "separator", "class": "ChemputerSeparator", "name": "separator", "current_volume": 0, "max_volume": 100, "necks": 1, "can_filter": False, "dead_volume": 2.5 },
    { "id": "buffer flask", "type": "flask", "x": 720, "y": 120, "internalId": 47, "label": "buffer flask", "buffer_flask": False, "class": "ChemputerFlask", "name": "buffer flask", "chemical": "", "current_volume": 0, "max_volume": 60, "can_filter": False },
    { "id": "chiller", "type": "chiller", "x": 480, "y": 360, "internalId": 37, "label": "chiller", "class": "PolarBearPlus", "name": "chiller", "min_temp": -40, "max_temp": 140, "port": 502, "address": "192.168.1.90", "connection_mode": "modbustcp", "temp_sensor": "external" },
    { "id": "thermocouple", "type": "custom", "x": 360, "y": 360, "customProperties": { "address": { "name": "address", "id": "address", "units": "", "type": "str" }, "connection_mode": { "name": "connection_mode", "id": "connection_mode", "units": "", "type": "str" }, "port": { "name": "port", "id": "port", "units": "", "type": "number" }, "name": { "name": "name", "id": "name", "units": "", "type": "str" }, "channel": { "name": "channel", "id": "channel", "units": "", "type": "str" } }, "internalId": 60, "label": "thermocouple", "class": "MCP9600Thermocouple", "address": "192.168.1.80", "connection_mode": "tcpip", "port": 5000, "name": "thermocouple", "channel": 3 },
    { "id": "MgSO4", "type": "cartridge", "x": 400, "y": 200, "internalId": 57, "label": "MgSO4", "class": "ChemputerCartridge", "name": "MgSO4", "chemical": "MgSO4" },
    {
      "id": "bme",
      "type": "custom",
      "x": 800,
      "y": 40,
      "customProperties": {
        "name": { "name": "name", "id": "name", "units": "", "type": "str" },
        "connection_mode": { "name": "connection_mode", "id": "connection_mode", "units": "", "type": "str" },
        "address": { "name": "address", "id": "address", "units": "", "type": "str" },
        "port": { "name": "port", "id": "port", "units": "", "type": "number" },
        "channel": { "name": "channel", "id": "channel", "units": "", "type": "number" }
      },
      "internalId": 51,
      "label": "bme",
      "class": "BME280Sensor",
      "name": "bme",
      "connection_mode": "tcpip",
      "address": "192.168.1.80",
      "port": 5000,
      "channel": 4
    },
    {
      "id": "conductivitysensor",
      "type": "conductivity_sensor",
      "x": 720,
      "y": 0,
      "internalId": 43,
      "label": "conductivitysensor",
      "connection_mode": "tcpip",
      "class": "ConductivitySensor",
      "name": "conductivitysensor",
      "port": 5000,
      "address": "192.168.1.80"
    }
  ],
  "links": [
    { "source": "tricont_0", "target": "tricont_1", "port": "(1,6)" },
    { "source": "tricont_1", "target": "tricont_0", "port": "(6,1)" },
    { "source": "tricont_1", "target": "tricont_2", "port": "(1,6)" },
    { "source": "tricont_2", "target": "tricont_1", "port": "(6,1)" },
    { "source": "tricont_2", "target": "tricont_3", "port": "(1,6)" },
    { "source": "tricont_3", "target": "tricont_2", "port": "(6,1)" },
    { "source": "tricont_3", "target": "tricont_7", "port": "(1,1)" },
    { "source": "tricont_7", "target": "tricont_3", "port": "(1,1)" },
    { "source": "tricont_7", "target": "tricont_6", "port": "(6,1)" },
    { "source": "tricont_6", "target": "tricont_7", "port": "(1,6)" },
    { "source": "tricont_6", "target": "tricont_5", "port": "(6,1)" },
    { "source": "tricont_5", "target": "tricont_6", "port": "(1,6)" },
    { "source": "tricont_4", "target": "waste_2", "port": "(6,0)" },
    { "source": "filter_2", "target": "collector", "port": "(,)" },
    { "source": "filter", "target": "filter_2", "port": "(,)" },
    { "source": "Manifold", "target": "filter", "port": "(1,0)" },
    { "source": "Manifold", "target": "filter_2", "port": "(2,0)" },
    { "source": "Manifold", "target": "collector", "port": "(3,0)" },
    { "source": "tricont_1", "target": "filter_2", "port": "(2,0)" },
    { "source": "tricont_5", "target": "tricont_4", "port": "(6,1)" },
    { "source": "tricont_4", "target": "tricont_5", "port": "(1,6)" },
    { "source": "tricont_0", "target": "waste", "port": "(6,0)" },
    { "source": "Trap", "target": "tricont_4", "port": "(0,5)" },
    { "source": "tricont_4", "target": "Trap", "port": "(5,0)" },
    { "source": "tricont_3", "target": "filter", "port": "(2,0)" },
    { "source": "tricont_0", "target": "buffer flask", "port": "(5,0)" },
    { "source": "buffer flask", "target": "tricont_0", "port": "(0,5)" },
    { "source": "tricont_0", "target": "separator", "port": "(4,bottom)" },
    { "source": "separator", "target": "tricont_0", "port": "(bottom,4)" },
    { "source": "collector", "target": "tricont_0", "port": "(0,2)" },
    { "source": "chiller", "target": "filter", "port": "(,)" },
    { "source": "chiller", "target": "filter_2", "port": "(,)" },
    { "source": "chiller", "target": "collector", "port": "(,)" },
    { "source": "thermocouple", "target": "filter", "port": "(,)" },
    { "source": "tricont_0", "target": "MgSO4", "port": "(3,in)" },
    { "source": "tricont_0", "target": "collector", "port": "(2,0)" },
    { "source": "MgSO4", "target": "filter", "port": "(out,0)" },
    { "source": "conductivitysensor", "target": "separator", "port": "(,)" }
  ]
}

# Mapping of Pumps to Available Reagent Ports (Approximation based on standard usage)
# Triconts have 6 ports + 1 center. Ports 1 & 6 are backbone. 
# Ports 2, 3, 4, 5 are candidates.
AVAILABLE_PORTS = {
    "tricont_0": [2], # 3 used by MgSO4, 4 by separator, 5 by buffer, 6 by waste
    "tricont_1": [3, 4, 5], # 2 used by filter_2
    "tricont_2": [2, 3, 4, 5], 
    "tricont_3": [3, 4, 5], # 2 used by filter
    "tricont_4": [2, 3, 4], # 5 used by Trap, 6 by waste_2
    "tricont_5": [2, 3, 4, 5],
    "tricont_6": [2, 3, 4, 5],
    "tricont_7": [2, 3, 4, 5]
}

class GeneratorService:
    def generate_xdl(self, experiment_name, steps):
        """Generates XDL XML content from list of steps."""
        root = ET.Element("Synthesis")
        
        # Add metadata or hardware block if needed, but synthesis steps are key
        procedure = ET.SubElement(root, "Procedure")
        
        for step in steps:
            # step = { type: "Add", params: { reagent: "water", volume: "10 ml", ... } }
            step_type = step.get("type")
            params = step.get("params", {})
            
            # Create Element with tag=step_type
            # Capitalize step type if needed (Add, Stir, etc.)
            elem = ET.SubElement(procedure, step_type)
            
            for k, v in params.items():
                # Keep 0 / False; skip only unset values.
                if v is not None and v != "":
                    elem.set(k, str(v))
            
            # Optional text content? Usually params are attributes in XDL
            
        # Pretty print
        xml_str = minidom.parseString(ET.tostring(root)).toprettyxml(indent="  ")
        return xml_str

    def generate_graph(self, experiment_name, reagents):
        """Generates Graph JSON merging base template with dynamic reagents."""
        graph = json.loads(json.dumps(BASE_GRAPH_TEMPLATE)) # Deep copy
        
        # Position logic
        # Start placing flasks around the top or sides
        x_start = 40
        y_start = -40
        x_step = 80
        
        current_pump_idx = 0
        # Per-call copy: ports are consumed below and must be free again next time.
        available_ports = copy.deepcopy(AVAILABLE_PORTS)
        pumps = list(available_ports.keys())
        
        # Filter existing static reagents if any in template?
        # Assuming template has NO reagent flasks.
        
        reagent_nodes = []
        reagent_links = []
        
        internal_id_counter = 100 # Start high to avoid conflicts
        
        for i, reagent in enumerate(reagents):
            r_name = reagent.get("name", f"reagent_{i}")
            r_vol = reagent.get("max_volume", 100)
            
            # Create Node
            node = {
                "id": r_name,
                "type": "flask",
                "x": x_start + (i % 8) * x_step, # Simple grid layout
                "y": y_start - (int(i / 8) * 80), 
                "internalId": internal_id_counter,
                "label": r_name,
                "class": "ChemputerFlask",
                "name": r_name,
                "chemical": r_name,
                "current_volume": r_vol,
                "max_volume": r_vol,
                "can_filter": False,
                "buffer_flask": False
            }
            reagent_nodes.append(node)
            internal_id_counter += 1
            
            # Create Link
            # Find a pump with free port
            assigned = False
            for _ in range(len(pumps)):
                pump_name = pumps[current_pump_idx]
                ports = available_ports[pump_name]
                
                if ports:
                    port = ports.pop(0) # Take first available
                    
                    link = {
                        "source": r_name,
                        "target": pump_name,
                        "port": f"(0,{port})" # 0 for flask, port for pump
                    }
                    reagent_links.append(link)
                    assigned = True
                    break
                
                # Move to next pump
                current_pump_idx = (current_pump_idx + 1) % len(pumps)
            
            if not assigned:
                # Fallback: Just link to tricont_0 port 1 (backbone collision, but user can fix)
                link = { "source": r_name, "target": "tricont_0", "port": "(0,1)" }
                reagent_links.append(link)

        # Merge
        graph["nodes"].extend(reagent_nodes)
        graph["links"].extend(reagent_links)
        
        return graph

    def save_recipe(self, name, xdl_content, graph_content):
        safe_name = safe_recipe_name(name)
        recipe_dir = config.GENERATED_DIR / safe_name
        recipe_dir.mkdir(parents=True, exist_ok=True)

        xdl_path = recipe_dir / f"{safe_name}.xdl"
        json_path = recipe_dir / f"{safe_name}.json"
        xdl_path.write_text(xdl_content)
        json_path.write_text(json.dumps(graph_content, indent=2))
        return str(xdl_path), str(json_path)


def safe_recipe_name(name: str) -> str:
    """Recipe names become folder names: allow only letters, digits, - and _."""
    cleaned = "".join(c for c in name if c.isalnum() or c in "-_").strip()
    if not cleaned:
        raise ValueError("Recipe name must contain letters or digits")
    return cleaned


generator_service = GeneratorService()
