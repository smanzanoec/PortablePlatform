import pytest
from fastapi import HTTPException

from backend.paths import resolve_allowed


def test_path_inside_data_dir_is_allowed(data_dir):
    f = data_dir / "a.xdl"
    f.write_text("<Synthesis/>")
    assert resolve_allowed(str(f)) == f


def test_relative_path_resolves_against_data_roots(data_dir):
    (data_dir / "rel.json").write_text("{}")
    assert resolve_allowed("rel.json") == data_dir / "rel.json"


def test_path_outside_roots_is_denied(outside_dir):
    f = outside_dir / "secret.txt"
    f.write_text("x")
    with pytest.raises(HTTPException) as e:
        resolve_allowed(str(f))
    assert e.value.status_code == 403


def test_sibling_folder_with_same_prefix_is_denied(data_dir):
    # A plain startswith() check would let "<data>-evil" through.
    sibling = data_dir.parent / (data_dir.name + "-evil")
    sibling.mkdir(exist_ok=True)
    (sibling / "x.json").write_text("{}")
    with pytest.raises(HTTPException) as e:
        resolve_allowed(str(sibling / "x.json"))
    assert e.value.status_code == 403


def test_dotdot_escape_is_denied(data_dir, outside_dir):
    (outside_dir / "y.json").write_text("{}")
    with pytest.raises(HTTPException):
        resolve_allowed(str(data_dir / ".." / "outside" / "y.json"))


def test_symlink_pointing_outside_is_denied(data_dir, outside_dir):
    target = outside_dir / "t.json"
    target.write_text("{}")
    link = data_dir / "link.json"
    if not link.exists():
        link.symlink_to(target)
    with pytest.raises(HTTPException):
        resolve_allowed(str(link))


def test_suffix_restriction(data_dir):
    (data_dir / "code.py").write_text("print(1)")
    with pytest.raises(HTTPException) as e:
        resolve_allowed(str(data_dir / "code.py"), suffixes={".xdl", ".json"})
    assert e.value.status_code == 403


def test_csv_with_blank_cells_returns_null(client, data_dir):
    f = data_dir / "sensor.csv"
    f.write_text("time,temp\n1.0,\n2.0,20.5\n")
    r = client.get("/file_content", params={"path": str(f)})
    assert r.status_code == 200
    assert r.json() == [{"time": 1.0, "temp": None}, {"time": 2.0, "temp": 20.5}]


def test_file_content_cannot_read_outside(client, outside_dir):
    f = outside_dir / "secret.txt"
    f.write_text("x")
    assert client.get("/file_content", params={"path": str(f)}).status_code == 403


def test_file_save_only_writes_recipe_files(client, data_dir):
    py = data_dir / "evil.py"
    py.write_text("")
    r = client.post("/file/save", json={"file_path": str(py), "content": "import os"})
    assert r.status_code == 403
    assert py.read_text() == ""

    xdl = data_dir / "ok.xdl"
    xdl.write_text("old")
    r = client.post("/file/save", json={"file_path": str(xdl), "content": "new"})
    assert r.status_code == 200
    assert xdl.read_text() == "new"


def test_file_save_cannot_write_backend_code(client):
    import backend.main as m

    r = client.post("/file/save", json={"file_path": m.__file__, "content": "x"})
    assert r.status_code == 403


def test_extract_devices_requires_allowed_path(client, outside_dir, data_dir):
    (outside_dir / "g.json").write_text('{"nodes": []}')
    assert client.post("/graph/extract_devices", json={"file_path": str(outside_dir / "g.json")}).status_code == 403

    (data_dir / "g.json").write_text('{"nodes": [{"name": "p", "class": "C3000SyringePump", "connection_mode": "tcpip"}]}')
    r = client.post("/graph/extract_devices", json={"file_path": str(data_dir / "g.json")})
    assert r.status_code == 200
    assert r.json()["devices"][0]["name"] == "p"


def test_cors_rejects_unknown_origin(client):
    r = client.get("/status", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in r.headers
    r = client.get("/status", headers={"Origin": "http://localhost:5173"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
