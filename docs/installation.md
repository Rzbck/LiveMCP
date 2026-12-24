# Windows installation

1. Install Python 3.10 or newer and Git. Run the Quick start commands in the [README](../README.md).
2. Close Live. Find its installation directory, then `Resources\MIDI Remote Scripts`. The location depends on the installation; do not assume a drive letter. Back up any existing `AbletonMCP` folder. Copy the repository's `AbletonMCP_Remote_Script` folder there as `AbletonMCP` (containing `__init__.py`). Administrator permission may be needed. Alternatively use Live's supported user Remote Scripts location if available.
3. Launch Live. In Settings > Link, Tempo & MIDI, select AbletonMCP in an unused Control Surface slot. Set Input and Output to None. Do not replace your hardware control surface.
4. Configure your MCP client to launch the installed executable over stdio. Example JSON for clients accepting `mcpServers` (Claude Desktop, Cursor):

```json
{
  "mcpServers": {
    "LiveMCP": {
      "command": "C:\\path\\to\\LiveMCP\\.venv\\Scripts\\ableton-mcp.exe",
      "args": []
    }
  }
}
```

Replace the example path with the actual absolute path. Restart the client. Use one client instance initially. Other clients can use the same executable if they support local stdio MCP. Hosted clients without local process support need a separate bridge, not included here.

5. Ask the client to call `get_session_info`, then `get_scenes`. Confirm the results match Live before making changes.

## Configuration

| Variable | Default / purpose |
| --- | --- |
| `ABLETON_HOST` | localhost; keep local |
| `ABLETON_PORT` | 9877; must match Remote Script |
| `LIVEMCP_LIBRARY_CFG` | Explicit path to active Library.cfg; recommended when multiple versions exist |
| `LIVEMCP_USER_LIBRARY` | Explicit User Library directory override |

Library discovery otherwise selects the most recently modified Library.cfg. This is a heuristic, not a guarantee of the active version. Collection writes require Live closed.

## Updating and removing

Save your set, close Live, pull the repository branch, reinstall with pip, and replace the Remote Script with the matching revision. Keep a backup. To uninstall, deselect the control surface, close Live, remove only the installed AbletonMCP folder and remove the MCP client entry. Presets can be removed separately. Never delete the entire User Library.
