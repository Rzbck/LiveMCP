# Architecture and safety

```text
MCP client -- stdio --> MCP_Server/server.py
                         |
                     TCP localhost:9877 (JSON)
                         |
               AbletonMCP Remote Script --> Live Object Model
```

The Python MCP server translates tool calls into JSON commands (`type`, `params`). The Remote Script returns a status and result or error message. Advanced operations are dispatched to Live's scheduled main-thread processing. The offline helpers `paths.py`, `collections.py` and `rack_generator.py` operate on local files instead of the Live Object Model.

The socket is not authenticated. Keep it on loopback; do not expose it to a network. Any local process able to connect may control Live. MCP clients must be trusted. Expected-name guards reduce accidental edits but do not replace backups or user confirmation. The fork disables server telemetry decorators and startup reporting; legacy upstream telemetry source remains in the tree but is not used by the normal server path.

The core is controller-independent. Windows-specific save automation and experimental file-format editing have narrower compatibility than ordinary Live Object Model commands. No complete regression suite or clean-machine validation is available yet.
