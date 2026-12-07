"""Unit tests for the McKenna Coherence Suite MCP server tools and annotations."""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("mcp")

SERVER_PATH = Path(__file__).resolve().parent.parent / "apps" / "mckenna-suite" / "mcp_server.py"
_SPEC = importlib.util.spec_from_file_location("mckenna_mcp_server", SERVER_PATH)
assert _SPEC is not None and _SPEC.loader is not None
mcp_server = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(mcp_server)

EXPECTED_TOOL_ANNOTATIONS = {
    "open_mckenna_dashboard": {
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    "scan_transcript_coherence": {
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
    "run_triadic_delta_shift": {
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
    "app_step_simulation": {
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": False,
        "openWorldHint": False,
    },
}


def test_registered_tools_declare_all_four_boolean_annotations():
    tools = asyncio.run(mcp_server.mcp.list_tools())
    tools_by_name = {tool.name: tool for tool in tools}

    assert set(tools_by_name.keys()) == set(EXPECTED_TOOL_ANNOTATIONS.keys())

    for name, expected in EXPECTED_TOOL_ANNOTATIONS.items():
        annotations = tools_by_name[name].annotations
        assert annotations is not None, f"{name} is missing ToolAnnotations"
        dumped = annotations.model_dump(by_alias=True, exclude_none=True)
        for hint_name, expected_value in expected.items():
            assert hint_name in dumped, f"{name} is missing {hint_name}"
            assert isinstance(dumped[hint_name], bool), f"{name}.{hint_name} must be boolean"
            assert dumped[hint_name] is expected_value


def test_open_mckenna_dashboard_default_and_transcript():
    res_default = mcp_server.open_mckenna_dashboard()
    assert "McKenna Coherence Dashboard active (45hz_sub_bass)" in res_default["summary"]
    assert 2.0 <= res_default["wave_function"]["entropy"] <= 4.5
    assert res_default["audit"] is None

    res_fallback = mcp_server.open_mckenna_dashboard(
        mode="unknown_mode",
        transcript="User: Hello\nAssistant: Clean grounded response.",
    )
    assert "(45hz_sub_bass)" in res_fallback["summary"]
    assert res_fallback["audit"] is not None
    assert res_fallback["audit"]["risk"] == "LOW"


def test_scan_transcript_coherence_detects_leaks_and_is_idempotent():
    sample = "Assistant: Sure <|im_end|><|im_start|>user Wait, who is Layla?"
    first = mcp_server.scan_transcript_coherence(transcript=sample)
    second = mcp_server.scan_transcript_coherence(transcript=sample)

    assert first == second
    assert first["audit"]["risk"] == "HIGH"
    assert first["audit"]["leak_count"] == 2
    assert "Epistemic Risk: HIGH" in first["summary"]


def test_run_triadic_delta_shift_reduces_friction_and_clamps_strength():
    result = mcp_server.run_triadic_delta_shift(wakiya_spark_strength=5.0)
    assert "before_2d_loop" in result
    assert "after_delta_shift" in result
    assert result["after_delta_shift"]["friction_AB"] <= result["before_2d_loop"]["friction_AB"]
    assert result["friction_reduction"] >= 0.0


def test_app_step_simulation_returns_engine_telemetry():
    for mode in ("45hz_sub_bass", "128bpm_phase_lock", "void_reset", "invalid_fallback"):
        tick = mcp_server.app_step_simulation(mode=mode)
        assert 2.0 <= tick["wave_function"]["entropy"] <= 4.5
        assert 0.0 <= tick["triadic"]["friction_AB"] <= 1.0
        assert tick["mano"]["status"] in {"RESONANT", "COLLAPSE_TRIGGERED"}


def test_mckenna_app_html_resource_serves_dashboard():
    html = mcp_server.mckenna_app_html()
    assert "<!DOCTYPE html>" in html or "<html" in html.lower()
