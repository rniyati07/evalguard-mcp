# Architecture and MCP communication

## System diagram

```mermaid
flowchart TD
    User["Developer / tester"] --> UI
    subgraph Host["MCP host application"]
        UI["Inspector UI"] --> Client["MCP client"]
    end
    Client <-->|"JSON-RPC requests and responses over stdio"| Server
    subgraph EvalGuard["EvalGuard MCP server process"]
        Server["server.py - MCPServer"]
        Server -->|"evaluate_responses / compare_prompt_versions"| Evaluator["evaluator.py - deterministic assertions and metrics"]
        Evaluator --> Loader["data_loader.py - file and schema validation"]
        Loader --> Suite["data/suites/customer_support.json"]
        Loader --> Runs["data/runs/baseline.json and candidate.json"]
    end
```

## Responsibilities

| Module | Responsibility |
|---|---|
| `server.py` | Creates the MCP server, registers two tools with typed string inputs and read-only annotations, converts `DataValidationError` into `ToolError`, and serves stdio. |
| `data_loader.py` | Restricts file IDs, resolves paths under `data`, parses strict JSON, validates supported assertions, and requires each run to contain one response for every suite case. |
| `evaluator.py` | Evaluates each assertion, marks a case as passed when all assertions pass, computes metrics, and compares case outcomes across runs. |
| `data/` | Contains the test suite and saved synthetic response collections. |

## Communication sequence

The following diagram follows the legacy connection shown in the existing Inspector screenshots.

```mermaid
sequenceDiagram
    actor User as Developer
    participant Client as Inspector MCP client
    participant Server as EvalGuard MCPServer
    participant Engine as Evaluator
    participant Loader as Data loader
    User->>Client: Connect to Python server
    Client->>Server: initialize
    Server-->>Client: Protocol version and capabilities
    Client->>Server: notifications/initialized
    Client->>Server: tools/list
    Server-->>Client: Two tool definitions and schemas
    User->>Client: Select evaluate_responses and enter IDs
    Client->>Server: tools/call (name and arguments)
    Server->>Engine: evaluate_responses(suite_id, run_id)
    Engine->>Loader: Load suite and run
    Loader-->>Engine: Validated JSON data
    Engine->>Engine: Apply assertions and compute pass rate
    Engine-->>Server: Evaluation dictionary
    Server-->>Client: MCP result with structured content
    Client-->>User: Display results
```

1. **Connect.** Inspector launches `server.py` with the selected Python executable and communicates through stdio. In the legacy handshake, client and server exchange initialization information before normal operations.
2. **Discover.** The client calls `tools/list`. The SDK returns registered tool names, descriptions and JSON input schemas generated from function signatures and field metadata.
3. **Select and call.** The developer chooses a tool in Inspector. An AI host can also select a tool through its own interaction flow. The client sends `tools/call` containing the tool name and argument object.
4. **Process.** The SDK validates the arguments and dispatches the request. EvalGuard loads and validates the suite and run files, applies assertions and constructs the evaluation dictionary. Comparison evaluates both collections with the same suite, then classifies every test case by the direction of change.
5. **Return.** The SDK serializes the dictionary as an MCP tool result for display or downstream use. A data validation failure becomes a `ToolError`, which the client can display. The stdio connection can accept subsequent calls after a rejected request.

The modern 2026-07-28 protocol uses self-contained requests and optional `server/discover` instead of the legacy handshake. The installed SDK handles negotiation and is tested using both automatic and explicit legacy connection modes. [MCP architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture), [SDK protocol versions](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/protocol-versions.md)

## Example request

Illustrative legacy JSON-RPC tool invocation after initialization:

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "evaluate_responses",
    "arguments": {
      "suite_id": "customer_support",
      "run_id": "baseline"
    }
  }
}
```

The tool's structured output includes `pass_rate_percent: 80.0`, failed case IDs and per-case assertion results. See [the tool reference](tools.md) for the complete output contract. [MCP tool specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)
