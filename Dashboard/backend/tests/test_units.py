import asyncio
import json

import pytest

from backend.device_commands import SERIAL_COMMANDS
from backend.generator_service import AVAILABLE_PORTS, generator_service, safe_recipe_name
from backend.log_stream import LogStream
from backend.serial_labware_service import serial_service
from backend.xdl_parser import parse_xdl_steps


# --- XDL parsing ---------------------------------------------------------

@pytest.mark.parametrize(
    "xml",
    [
        "<Synthesis><Hardware/><Procedure><Add vessel='r' volume='5 ml'/><Stir time='1 h'/></Procedure></Synthesis>",
        "<Procedure><Add vessel='r' volume='5 ml'/><Stir time='1 h'/></Procedure>",
        "<XDL><Synthesis><Procedure><Add vessel='r' volume='5 ml'/><!-- c --><Stir time='1 h'/></Procedure></Synthesis></XDL>",
        "<Synthesis xmlns='http://x'><Procedure><Add vessel='r' volume='5 ml'/><Stir time='1 h'/></Procedure></Synthesis>",
    ],
)
def test_parse_xdl_steps(tmp_path, xml):
    f = tmp_path / "a.xdl"
    f.write_text(xml)
    steps = parse_xdl_steps(f)
    assert [s["type"] for s in steps] == ["Add", "Stir"]
    assert steps[0]["details"] == {"vessel": "r", "volume": "5 ml"}


# --- Log stream ----------------------------------------------------------

def test_every_subscriber_gets_every_chunk():
    stream = LogStream()
    finished = {"v": False}

    async def collect():
        return [c async for c in stream.follow(until=lambda: finished["v"], poll_interval=0.01)]

    async def main():
        a = asyncio.create_task(collect())
        b = asyncio.create_task(collect())
        await asyncio.sleep(0.02)
        for i in range(5):
            stream.publish(f"line{i}\n")
            await asyncio.sleep(0.005)
        finished["v"] = True
        return await a, await b

    a, b = asyncio.run(main())
    assert "".join(a) == "".join(b) == "".join(f"line{i}\n" for i in range(5))


def test_replay_and_buffer_limit():
    stream = LogStream(max_chunks=3)
    for i in range(5):
        stream.publish(str(i))
    items, cursor = stream.read_from(0)
    assert items == ["2", "3", "4"] and cursor == 5
    stream.clear()
    assert stream.read_from(0)[0] == []


# --- Device command allowlist --------------------------------------------

class FakePump:
    def withdraw(self, increments, speed):
        return f"withdrew {increments}"

    def _private(self):
        return "should not run"


def test_device_commands_are_allowlisted(client):
    serial_service.devices["pump"] = FakePump()
    serial_service.device_types["pump"] = "C3000SyringePump"
    serial_service.device_status["pump"] = {"connected": False}
    try:
        ok = client.post(
            "/serial/device/execute",
            json={"device_name": "pump", "command": "withdraw", "args": {"increments": 5, "speed": 1}},
        )
        assert ok.status_code == 200 and ok.json()["result"] == "withdrew 5"
        for bad in ("_private", "__class__", "__init__"):
            r = client.post("/serial/device/execute", json={"device_name": "pump", "command": bad, "args": {}})
            assert r.status_code == 400 and "not allowed" in r.json()["detail"]
    finally:
        serial_service.remove_device("pump")


def test_allowlist_matches_ui_commands():
    assert "withdraw" in SERIAL_COMMANDS["C3000SyringePump"]
    assert "set_temperature" in SERIAL_COMMANDS["PolarBearPlus"]


# --- Generator -----------------------------------------------------------

def test_generator_does_not_use_up_ports_between_calls():
    before = json.dumps(AVAILABLE_PORTS, sort_keys=True)
    reagents = [{"name": f"r{i}"} for i in range(3)]
    g1 = generator_service.generate_graph("a", reagents)
    g2 = generator_service.generate_graph("b", reagents)
    ports = lambda g: [l["port"] for l in g["links"] if l["source"].startswith("r")]  # noqa: E731
    assert ports(g1) == ports(g2)
    assert json.dumps(AVAILABLE_PORTS, sort_keys=True) == before


def test_generator_keeps_zero_values():
    xml = generator_service.generate_xdl("x", [{"type": "HeatChill", "params": {"temp": 0, "vessel": "r", "time": ""}}])
    assert 'temp="0"' in xml and "time=" not in xml


@pytest.mark.parametrize("bad", ["../../etc", "a/b", "..", "   "])
def test_recipe_name_cannot_escape_folder(bad):
    if bad.strip(" ./") == "":
        with pytest.raises(ValueError):
            safe_recipe_name(bad)
    else:
        assert "/" not in safe_recipe_name(bad) and ".." not in safe_recipe_name(bad)


def test_generate_endpoint_writes_into_generated_dir(client, generated_dir):
    r = client.post("/generate", json={"name": "../escape", "steps": [], "reagents": []})
    assert r.status_code == 200
    assert r.json()["xdl_path"].startswith(str(generated_dir))
