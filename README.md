# EvalGuard MCP

Evaluate saved AI responses and detect prompt regressions through the Model Context Protocol (MCP).

EvalGuard is a Python MCP server that exposes deterministic response evaluation and prompt comparison as two read-only tools. The sample use case is a fictional e-commerce customer support assistant.

## Problem and use case

Changing a customer support prompt can improve one answer while breaking another. For example, a more conversational prompt might omit a refund deadline, return condition or required JSON field. Manually reviewing every response after a change is time-consuming and can miss regressions.

EvalGuard evaluates two collections of saved responses against a common test suite. An MCP-compatible application can discover and call the evaluation tools, review individual failures and identify which test cases improved or regressed. This makes prompt changes easier to review before deploying them.

The included `baseline` (v1) and `candidate` (v2) collections are **synthetic response fixtures** written to demonstrate evaluation scenarios. The prompts describe the intended tasks, and both runs have `source: synthetic_fixture`. No live LLM calls, model benchmarking or production customer data are involved. Actual LLM-generated responses can be collected separately and saved in the same run format for evaluation.

## Features

- Four assertion types for exact text, required text, prohibited text and required JSON keys.
- Per-case results, assertion explanations, failed case IDs and pass rates.
- Directional regression comparison with improvements and unchanged outcomes.
- Validation of suite and run data and clear MCP tool errors.
- Local stdio connection with no API key or external service required for evaluation.

## Architecture

```mermaid
flowchart LR
    subgraph Host["MCP host (Inspector)"]
        UI["User / Inspector UI"] --> Client["MCP client"]
    end
    Client <-->|"MCP JSON-RPC over stdio"| Server["server.py — MCPServer"]
    Server --> Engine["evaluator.py"]
    Engine --> Loader["data_loader.py"]
    Loader --> Suites["data/suites/*.json"]
    Loader --> Runs["data/runs/*.json"]
```

The server registers the two tools, the evaluator applies assertions and computes metrics, and the loader reads and validates the local JSON files. The SDK handles protocol messages and returns tool results to the client. See the [architecture and communication flow](docs/architecture.md).

## Technology stack

| Component | Technology |
|---|---|
| Language | Python 3.13.3 |
| Protocol | Model Context Protocol, stdio transport |
| SDK | MCP Python SDK 2.4.1 |
| Validation | Python standard library, Pydantic for tool parameters |
| Data | JSON test suites and response collections |
| Testing | Pytest 9.2.0, MCP SDK client |
| Demonstration | MCP Inspector 2.20.0 (existing screenshots) |

## Project structure

```text
evalguard-mcp/
├── server.py                 # MCP server and tool definitions
├── evaluator.py              # Assertions, metrics and comparison
├── data_loader.py            # JSON loading and validation
├── requirements.txt          # Pinned Python environment
├── data/
│   ├── suites/
│   │   └── customer_support.json
│   └── runs/
│       ├── baseline.json
│       └── candidate.json
├── tests/
│   ├── test_data_loader.py
│   ├── test_evaluator.py
│   └── test_mcp_server.py
├── docs/                     # Assignment explanations and reference guides
├── screenshots/              # Existing MCP Inspector demonstrations
└── README.md
```

## Setup

The verified environment is Windows with Python 3.13.3. Open PowerShell in the cloned repository directory. Install Python 3.13 and, for the Inspector demonstration, a Node.js version supported by the [official Inspector documentation](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector).

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip show mcp pytest
```

The pinned requirements include the Windows-specific `pywin32` package. Using the virtual environment executable directly also avoids PowerShell activation-policy issues.

### Run the server

```powershell
.\.venv\Scripts\python.exe server.py
```

The server waits for MCP protocol messages over stdin and writes replies over stdout. Stop a manually launched server with `Ctrl+C` before continuing to Inspector, which launches its own server process.

### Connect MCP Inspector

From the repository directory, launch Inspector with the server command and script path.

```powershell
npx @modelcontextprotocol/inspector .\.venv\Scripts\python.exe server.py
```

Alternatively, launch `npx @modelcontextprotocol/inspector` and enter the following in the Inspector server configuration.

| Setting | Value |
|---|---|
| Transport | STDIO |
| Command | Absolute path to `.venv\Scripts\python.exe` |
| Arguments | Absolute path to `server.py` |

1. Open the URL printed by Inspector and connect to the server.
2. Open the **Tools** tab and discover the available tools.
3. Choose a tool and enter the arguments shown below.
4. Execute the tool and inspect the results and protocol messages.

## MCP tools

Both tools accept required string arguments and return structured JSON. IDs refer to file names without the `.json` extension.

| Tool | Arguments | Output |
|---|---|---|
| `evaluate_responses` | `suite_id`, `run_id` | Evaluation metrics and detailed case results |
| `compare_prompt_versions` | `suite_id`, `baseline_run_id`, `candidate_run_id` | Run summaries, pass-rate change and case transition lists |

### Example 1 — evaluate a response collection

Select `evaluate_responses` in Inspector and enter:

```json
{"suite_id": "customer_support", "run_id": "baseline"}
```

Result excerpt (the complete output contains detailed case results):

```json
{
  "suite_id": "customer_support",
  "run_id": "baseline",
  "prompt_version": "v1",
  "source": "synthetic_fixture",
  "total_cases": 10,
  "passed": 8,
  "failed": 2,
  "pass_rate_percent": 80.0,
  "failed_case_ids": ["TC-04", "TC-09"]
}
```

Repeat with `run_id` set to `candidate` to get 7 passed cases, 3 failures and a 70% pass rate.

### Example 2 — compare prompt versions

Select `compare_prompt_versions` and enter:

```json
{
  "suite_id": "customer_support",
  "baseline_run_id": "baseline",
  "candidate_run_id": "candidate"
}
```

Result excerpt (the complete output also contains both run summaries):

```json
{
  "pass_rate_change_pp": -10.0,
  "improvements": ["TC-04"],
  "regressions": ["TC-03", "TC-08"],
  "stable_passes": ["TC-01", "TC-02", "TC-05", "TC-06", "TC-07", "TC-10"],
  "stable_failures": ["TC-09"],
  "summary": {
    "improvements": 1,
    "regressions": 2,
    "stable_passes": 6,
    "stable_failures": 1
  }
}
```

Swapping the two run IDs reverses the direction of comparison and produces a gain of 10 percentage points, two improvements and one regression.

### Example 3 — invalid input

Call `evaluate_responses` with `suite_id: customer_support` and `run_id: nonexistent_run`. Inspector displays a tool error containing `File not found: nonexistent_run.json`. Correct the ID to retry.

For detailed parameter definitions, assertions, output fields and dataset formats, see the [tool reference](docs/tools.md).

## Evaluation results

| Run | Total cases | Passed | Failed | Pass rate | Failed cases |
|---|---:|---:|---:|---:|---|
| Baseline (v1) | 10 | 8 | 2 | 80% | TC-04, TC-09 |
| Candidate (v2) | 10 | 7 | 3 | 70% | TC-03, TC-08, TC-09 |

The candidate gained one passing case (TC-04, return conditions) and lost two (TC-03, refund timeline, and TC-08, cancellation condition). TC-09 still fails because its ticket response does not satisfy the JSON assertion. The synthetic candidate therefore has a net decline of 10 percentage points.

## Automated tests

Run the complete test suite from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Verified on 23 December 2026, using Python 3.13.3, MCP SDK 2.4.1 and Pytest 9.2.0.

```text
96 passed in 48.89s
```

The tests cover all four assertion types, metric calculations, comparison direction, identical runs, edge cases, invalid suite and run data, and MCP discovery, execution and error recovery over real stdio subprocess connections. Both automatic and legacy protocol negotiation are tested. Runtime can vary by machine.

## Demonstration screenshots

The following are the existing MCP Inspector captures from the integration phase, verified against the current evaluation outputs.

| Screenshot | Demonstrated result |
|---|---|
| [Tool discovery](screenshots/01_tool_discovery.png) | Two available read-only tools and required parameters |
| [Baseline evaluation](screenshots/02_baseline_evaluation.png) | 80% pass rate |
| [Candidate evaluation](screenshots/03_candidate_evaluation.png) | 70% pass rate |
| [Prompt comparison](screenshots/04_prompt_comparison.png) | −10 percentage points, 1 improvement, 2 regressions |
| [Reverse comparison](screenshots/05_reverse_comparison.png) | +10 percentage points, 2 improvements, 1 regression |
| [Error handling](screenshots/06_error_handling.png) | File-not-found tool error |

**Tool discovery**

![Inspector showing both EvalGuard MCP tools](screenshots/01_tool_discovery.png)

**Prompt regression comparison**

![Inspector showing regression categories and pass-rate change](screenshots/04_prompt_comparison.png)

## Scope and limitations

The evaluator applies explicit rules to saved responses. Text checks are substring-based and cannot judge semantic correctness, factual accuracy, tone or completeness beyond the configured assertions. JSON checks verify object structure and required top-level key presence. The results are reproducible for the same fixtures and rules. A representative suite and real model outputs are needed to assess a deployed assistant.

## Supporting documentation

- [MCP fundamentals and use-case research](docs/mcp-fundamentals.md)
- [Architecture diagram and communication sequence](docs/architecture.md)
- [Tool and dataset reference](docs/tools.md)
- [Troubleshooting and debugging record](docs/troubleshooting.md)

## Official references

- [Model Context Protocol](https://modelcontextprotocol.io/)
- [MCP architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)
- [MCP tool specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
- [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/)
- [MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector)
- [MCP reference server implementations](https://github.com/modelcontextprotocol/servers)
