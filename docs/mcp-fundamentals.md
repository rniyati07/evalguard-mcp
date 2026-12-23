# MCP fundamentals and use-case research

## What is MCP and why is it useful?

The Model Context Protocol is an open standard for connecting applications that use AI to external capabilities and information. It defines a common way for an application to discover what a server offers, describe its inputs, request an operation and receive a result. An application can connect to multiple compatible servers and use their capabilities without developing a separate protocol for each integration.

For EvalGuard, an AI application can call repeatable prompt evaluation and regression-analysis functions through MCP. The application can present the results to a developer or use them as context for understanding a failed test. The evaluation remains independent of the selected model or application. [Official architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)

## Host, client and server

| Component | Role | EvalGuard example |
|---|---|---|
| Host | Application that manages the user interaction and MCP connections | Inspector's user interface during demonstration, or an MCP-compatible AI application |
| Client | Protocol component inside the host that exchanges messages with a server | Inspector's MCP connection, or the Python SDK client used in tests |
| Server | Process that exposes capabilities and fulfills requests | The `MCPServer` instance in `server.py` |

The host can manage connections to multiple servers. Each client communicates with a particular server. The server can use local code, files or external services to fulfill a request. [Official architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)

## Tools, resources and prompts

| Primitive | Purpose | Example |
|---|---|---|
| Tools | Callable functions with input schemas and results | Evaluate a run or compare prompt versions |
| Resources | Information the application can retrieve as context, identified by a URI | A readable document or database record |
| Prompts | Reusable message templates a user can select | A template for summarizing a weekly report |

EvalGuard exposes two tools. Its suite and run files are accessed internally by the loader, and the prompts contained in suite cases are evaluation data. The server registers no MCP resources or MCP prompts. [Python SDK first steps](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/)

## Client-server communication

MCP exchanges structured JSON-RPC messages. A client can connect via local standard input and output (stdio) or, for suitable remote servers, Streamable HTTP. EvalGuard uses stdio. The client finds available tools using `tools/list`, selects one and invokes `tools/call` with its name and arguments. The server's SDK processes the request, validates parameters and invokes the corresponding function. The client receives formatted results or an error.

Earlier MCP revisions use an `initialize` exchange and an initialized notification before tool requests. The 2026-07-28 revision allows self-contained requests with an optional `server/discover` call. The existing Inspector screenshots show the legacy initialization sequence. Both automatic and legacy negotiation are covered in the automated tests. [Architecture overview](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture), [SDK protocol versions](https://github.com/modelcontextprotocol/python-sdk/blob/main/docs/protocol-versions.md)

See [architecture and execution flow](architecture.md) for the detailed request sequence.

## Traditional API integration and MCP

| Aspect | Traditional API integration | MCP |
|---|---|---|
| Interface | Provider-specific endpoints and request formats | Standard protocol methods for exposing and invoking capabilities |
| Capability discovery | Application-specific documentation or descriptions such as OpenAPI | Standard discovery and schemas for tools, resources and prompts |
| Typical consumer | Any application written to call the API | MCP clients within AI hosts or developer tools |
| Integration | Application developers implement the interface for each service | Compatible clients can reuse the same MCP interaction model across servers |
| Execution | Service processes requests using its own implementation | MCP server calls underlying functions, files or APIs and returns results |

MCP can wrap a traditional API, and servers still need application-specific business logic. EvalGuard wraps local Python functions and JSON files, providing a standardized entry point for clients. [MCP overview](https://modelcontextprotocol.io/)

## Research and use-case selection

The official MCP reference server collection illustrates different integration patterns.

- **Filesystem** exposes controlled file operations, allowing an application to work with local data. EvalGuard similarly reads local data through a restricted loader. [Filesystem reference server](https://github.com/modelcontextprotocol/servers/blob/main/src/filesystem/README.md)
- **Fetch** retrieves web content through a tool interface, showing how a server can expose a service capability to an AI application. [Fetch reference server](https://github.com/modelcontextprotocol/servers/blob/main/src/fetch/README.md)
- **Everything** demonstrates the protocol's primitives and provides a reference for experimenting with MCP features. [Reference server collection](https://github.com/modelcontextprotocol/servers)

Prompt quality evaluation is a meaningful use case because support assistants must consistently respect policies and requested response formats. Small template changes can have conflicting effects across test cases. EvalGuard applies the same suite to saved baseline and candidate collections, exposing reproducible test results through discoverable MCP tools. A developer can inspect which exact policy or formatting requirement failed before deciding how to revise a prompt.

The project demonstrates the workflow using synthetic fixtures for fictional customer support tasks. It can also evaluate separately collected real model responses using the documented JSON format. [Tool and dataset reference](tools.md)
