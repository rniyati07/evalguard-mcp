from typing import Annotated, Any

from pydantic import Field
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

from data_loader import DataValidationError
from evaluator import evaluate_responses as evaluate_run
from evaluator import compare_prompt_versions as compare_runs


# Initialize the MCP server
mcp = MCPServer(
    "EvalGuard MCP",
    instructions=(
        "Evaluate saved AI responses against predefined test suites "
        "and compare response collections to identify prompt regressions. "
        "The available sample test suite is customer_support, "
        "with baseline and candidate response collections."
    ),
)


# Tool 1: Response Evaluation
@mcp.tool(
    title="Evaluate AI Responses",
    annotations=ToolAnnotations(
        read_only_hint=True,
        open_world_hint=False,
    ),
)
def evaluate_responses(
    suite_id: Annotated[
        str,
        Field(description="Evaluation test suite identifier.")
    ],
    run_id: Annotated[
        str,
        Field(description="Response collection identifier.")
    ],
) -> dict[str, Any]:
    """
    Evaluate a saved AI response collection against a test suite.

    Returns pass rates, failed test cases, individual assertion
    results and response evaluation details.
    """

    try:
        return evaluate_run(suite_id, run_id)

    except DataValidationError as exc:
        raise ToolError(str(exc)) from exc


# Tool 2: Prompt Regression Comparison
@mcp.tool(
    title="Compare Prompt Versions",
    annotations=ToolAnnotations(
        read_only_hint=True,
        open_world_hint=False,
    ),
)
def compare_prompt_versions(
    suite_id: Annotated[
        str,
        Field(description="Common evaluation test suite identifier.")
    ],
    baseline_run_id: Annotated[
        str,
        Field(description="Original prompt response collection.")
    ],
    candidate_run_id: Annotated[
        str,
        Field(description="Modified prompt response collection.")
    ],
) -> dict[str, Any]:
    """
    Compare two AI response collections using the same test suite.

    Returns evaluation summaries, pass rate changes, improvements,
    regressions and unchanged test cases.
    """

    try:
        return compare_runs(
            suite_id,
            baseline_run_id,
            candidate_run_id,
        )

    except DataValidationError as exc:
        raise ToolError(str(exc)) from exc


# Start the MCP server using standard input/output transport
if __name__ == "__main__":
    mcp.run(transport="stdio")
