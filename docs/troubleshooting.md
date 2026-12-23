# Troubleshooting and debugging

## Environment and connection

| Symptom | Likely cause and resolution |
|---|---|
| `ModuleNotFoundError: No module named 'mcp'` | Select the project virtual environment and install `requirements.txt` with its Python executable. |
| Wrong SDK API or import errors | Verify `python -m pip show mcp` from the environment. This project was tested with MCP SDK 2.4.1. |
| Python executable is inaccessible | Verify the Python installation and recreate the virtual environment if its base interpreter has moved. The execution account must have permission to run it. |
| Inspector cannot start | Verify Node.js and `npx` are available and compatible with your Inspector version. See the [official Inspector setup](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector). |
| Inspector fails to connect | Select STDIO and provide the correct Python executable and script paths. Use absolute paths if Inspector is launched from another directory. |
| Running `server.py` appears to hang | The server is waiting for MCP input over stdio. Connect through a client or stop the manual process with `Ctrl+C`. |
| Unexpected protocol output | Keep startup and diagnostic prints away from the protocol stdout stream. Use stderr for logging. [SDK transport guidance](https://py.sdk.modelcontextprotocol.io/run/) |

## Data and tool errors

| Error or symptom | Resolution |
|---|---|
| `File not found: nonexistent_run.json` | Select a run ID that exists under `data/runs/`, without the `.json` extension. The included IDs are `baseline` and `candidate`. |
| `Invalid file identifier` | Use only letters, digits, underscores and hyphens in the suite or run file ID. |
| `Cannot read ...` | Check file encoding and JSON syntax, including duplicate keys and invalid JSON constants. |
| `Suite ID mismatch` or `Run ID mismatch` | Ensure the ID field equals the filename stem. |
| `Run belongs to a different test suite` | Set the run's `suite_id` to the corresponding suite. |
| `Response IDs mismatch` | Add missing case responses and remove unexpected case IDs. Each test case must have one response. |
| `Unsupported assertion type` or `Invalid expected value` | Check the allowed rule types and expected input shape in the [tool reference](tools.md). |
| Tool executes successfully but a case fails | Inspect `assertion_results` and its `reason` value. A failed assertion is a normal evaluation result. |
| Negative pass-rate change | Check which run was entered as baseline and candidate. Candidate minus baseline determines the direction. |

## Debugging record — Phase 6

The initial automated run reported 90 passing tests and two failures. Both failures originated in test expectations about deeply nested JSON. Python 3.13.3 accepted the syntactically valid nested data. The tests were corrected to verify valid nested JSON and rejection of malformed nested JSON. Additional cases exercised legacy protocol negotiation and missing or incorrectly typed MCP tool arguments.

The `.gitignore` file also contained PowerShell here-string delimiters from its original creation. The stray lines were removed, preserving the intended ignore patterns for virtual environments, caches, compiled Python files and `.env`.

The managed execution environment initially denied access to the virtual environment's base Python executable. Running the existing interpreter with the necessary execution permission allowed the tests to proceed. No dependency changes were required.

The final test result was `96 passed in 48.89s` with Python 3.13.3, MCP SDK 2.4.1 and Pytest 9.2.0. All evaluation and MCP integration tests passed. No functional defect in the evaluator, data loader or server required a production code change during this phase.

The existing [Inspector error screenshot](../screenshots/06_error_handling.png) demonstrates a missing run being reported as a tool error. The automated tests additionally verify successful requests after invalid calls.

## Submission checklist

| Assignment deliverable | Repository evidence |
|---|---|
| Complete source code | [`server.py`](../server.py), [`evaluator.py`](../evaluator.py), [`data_loader.py`](../data_loader.py) |
| Setup instructions | [README](../README.md#setup) |
| Use-case description and purpose | [README](../README.md#problem-and-use-case), [research](mcp-fundamentals.md#research-and-use-case-selection) |
| MCP architecture diagram and communication process | [Architecture](architecture.md) |
| Tool documentation | [Tool reference](tools.md) |
| Tool discovery and execution screenshots | [README demonstrations](../README.md#demonstration-screenshots) |
| MCP fundamentals answers | [MCP fundamentals](mcp-fundamentals.md) |
| Testing and documented blockers | [README tests](../README.md#automated-tests), this troubleshooting guide |

The repository can be reviewed locally and submitted by its owner using the required GitHub repository link.
