import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List

NON_STEP_TAGS = {"Hardware", "Reagents", "Parameters", "Metadata", "Component", "Reagent", "Procedure"}


def _local(tag: str) -> str:
    """Strip an XML namespace: {http://...}Tag -> Tag."""
    return tag.split("}", 1)[1] if "}" in tag else tag


def parse_xdl_steps(path: Path) -> List[Dict[str, Any]]:
    """Return the procedure steps of an XDL file as {type, details, text} dicts.

    Handles <Synthesis><Procedure>...</Procedure></Synthesis>, a bare
    <Procedure>, and a root that wraps either of those.
    """
    root = ET.parse(path).getroot()

    main_block = root
    if _local(root.tag) not in ("Synthesis", "Procedure"):
        main_block = next((c for c in root if _local(c.tag) in ("Synthesis", "Procedure")), root)

    target = main_block
    if _local(main_block.tag) == "Synthesis":
        target = next((c for c in main_block if _local(c.tag) == "Procedure"), main_block)

    steps = []
    for child in target:
        if not isinstance(child.tag, str):  # comments / processing instructions
            continue
        tag = _local(child.tag)
        if tag in NON_STEP_TAGS:
            continue
        steps.append({"type": tag, "details": dict(child.attrib), "text": (child.text or "").strip()})
    return steps
