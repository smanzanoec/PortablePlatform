import json
from pathlib import Path
from typing import Any, Dict, List


def graph_uses_simulation(graph_file: Path) -> bool:
    """True if any node in the graph is marked ``connection_mode: simulated``.

    Falls back to True (the safe choice) when the graph cannot be read.
    """
    try:
        data = json.loads(Path(graph_file).read_text())
    except Exception:
        return True
    return any(
        str(node.get("connection_mode", "")).lower() == "simulated" for node in data.get("nodes", [])
    )


def extract_devices(graph: Dict[str, Any]) -> List[Dict[str, Any]]:
    """List the hardware nodes (those with a connection_mode) in a graph."""
    devices = []
    for node in graph.get("nodes", []):
        if "connection_mode" not in node:
            continue
        devices.append(
            {
                "name": node.get("name", node.get("id", "Unknown")),
                "type": node.get("class"),
                "connection_mode": node.get("connection_mode"),
                "address": node.get("address"),
                "port": node.get("port"),
                "switch_address": node.get("switch_address"),
                "syringe_size": node.get("syringe_size"),
                "channel": node.get("channel"),
            }
        )
    return devices
