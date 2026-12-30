"""Unit tests for the APSystems OpenAPI client helpers."""

from __future__ import annotations

import importlib.util
from pathlib import Path

API_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "apsystems_openapi"
    / "api.py"
)
SPEC = importlib.util.spec_from_file_location("apsystems_openapi_api", API_PATH)
assert SPEC and SPEC.loader
api = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(api)


def test_signature_uses_last_path_segment() -> None:
    signature = api.build_signature(
        app_id="appid",
        app_secret="secret",
        method="GET",
        path="/user/api/v2/systems/details/SID123",
        timestamp="1700000000000",
        nonce="abc123",
    )
    expected = api.build_signature(
        app_id="appid",
        app_secret="secret",
        method="GET",
        path="SID123",
        timestamp="1700000000000",
        nonce="abc123",
    )
    assert signature == expected
    assert api.last_path_segment("/user/api/v2/systems/details/SID123") == "SID123"


def test_query_ecu_id_uses_virtual_id() -> None:
    assert api.query_ecu_id("2030000001236-002405253708") == "002405253708"
    assert api.query_ecu_id("203000001234") == "203000001234"


def test_latest_power_and_float_parsing() -> None:
    assert api.parse_float("12.28") == 12.28
    assert api.parse_float("") is None
    assert api.latest_power_watts({"power": ["10", "20.5", "18"]}) == 18.0
    assert api.latest_power_watts({"power": []}) is None


def test_batch_and_summary_parsing() -> None:
    power = api.parse_batch_power(
        {"power": {"701000001234-1": [10, 20], "701000001234-2": ["5.5"]}}
    )
    assert power["701000001234"][1] == 20.0
    assert power["701000001234"][2] == 5.5

    energy = api.parse_batch_energy(
        {"energy": ["701000001234-1-1.24", "701000001234-2-0.80"]}
    )
    assert energy["701000001234"][1] == 1.24
    assert energy["701000001234"][2] == 0.80

    summary = api.parse_inverter_summary(
        {"d1": "1.0", "d2": "2.0", "t1": "10", "t2": "20"}
    )
    assert summary["today"] == 3.0
    assert summary["lifetime"] == 30.0
    assert api.parse_hourly_energy(["0.1", "0.2"]) == [0.1, 0.2]
