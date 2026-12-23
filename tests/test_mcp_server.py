import asyncio
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def server_client(mode="auto"):
    """Launch the same stdio entry point used by MCP Inspector."""
    return Client(
        StdioServerParameters(
            command=sys.executable,
            args=[str(PROJECT_ROOT / "server.py")],
            cwd=PROJECT_ROOT,
        ),
        read_timeout_seconds=15,
        mode=mode,
    )


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_tool_discovery(mode):
    async def check():
        async with server_client(mode) as client:
            result = await client.list_tools()
            tools = {tool.name: tool for tool in result.tools}
            expected = {
                "evaluate_responses": {"suite_id", "run_id"},
                "compare_prompt_versions": {"suite_id", "baseline_run_id", "candidate_run_id"},
            }
            assert set(tools) == set(expected)
            for name, fields in expected.items():
                tool = tools[name]
                assert tool.description
                assert set(tool.input_schema["properties"]) == fields
                assert set(tool.input_schema["required"]) == fields
                assert all(tool.input_schema["properties"][field]["type"] == "string" for field in fields)
                assert tool.annotations.read_only_hint is True
                assert tool.annotations.open_world_hint is False

    asyncio.run(check())


@pytest.mark.parametrize("mode", ["auto", "legacy"])
def test_evaluation_and_comparison_over_stdio(mode):
    async def check():
        async with server_client(mode) as client:
            for run_id, rate in [("baseline", 80.0), ("candidate", 70.0)]:
                result = await client.call_tool("evaluate_responses", {"suite_id": "customer_support", "run_id": run_id})
                assert not result.is_error
                assert result.structured_content["pass_rate_percent"] == rate
                assert result.structured_content["total_cases"] == 10
                assert len(result.structured_content["results"]) == 10

            result = await client.call_tool("compare_prompt_versions", {
                "suite_id": "customer_support", "baseline_run_id": "baseline", "candidate_run_id": "candidate",
            })
            assert not result.is_error
            assert result.structured_content["pass_rate_change_pp"] == -10.0
            assert result.structured_content["regressions"] == ["TC-03", "TC-08"]
            assert result.structured_content["improvements"] == ["TC-04"]

    asyncio.run(check())


@pytest.mark.parametrize(
    "name, arguments, message",
    [
        ("evaluate_responses", {"suite_id": "missing", "run_id": "baseline"}, "File not found: missing.json"),
        ("evaluate_responses", {"suite_id": "customer_support", "run_id": "missing"}, "File not found: missing.json"),
        ("evaluate_responses", {"suite_id": "../customer_support", "run_id": "baseline"}, "Invalid file identifier"),
        ("compare_prompt_versions", {"suite_id": "customer_support", "baseline_run_id": "baseline", "candidate_run_id": "missing"}, "File not found: missing.json"),
        ("evaluate_responses", {"suite_id": "customer_support"}, "run_id"),
        ("evaluate_responses", {"suite_id": "customer_support", "run_id": 123}, "run_id"),
    ],
)
def test_tool_error_and_recovery(name, arguments, message):
    async def check():
        async with server_client() as client:
            result = await client.call_tool(name, arguments)
            assert result.is_error
            assert any(message in getattr(item, "text", "") for item in result.content)

            # One bad request should not prevent further valid calls.
            valid = await client.call_tool("evaluate_responses", {"suite_id": "customer_support", "run_id": "baseline"})
            assert not valid.is_error
            assert valid.structured_content["pass_rate_percent"] == 80.0

    asyncio.run(check())
