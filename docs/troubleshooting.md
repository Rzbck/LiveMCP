# Troubleshooting

| Symptom | Action |
| --- | --- |
| Control Surface missing | Verify folder name and `__init__.py`, restart Live, inspect Live Log.txt |
| Connection refused | Check selected control surface, matching script revision and TCP port 9877 |
| MCP client cannot start | Verify absolute executable path and run pip install -e . in the intended environment |
| Wrong track or parameter | Refresh session and parameter indices; use exact expected names |
| Parameter rejected | Check native range, enabled state and quantized choices |
| Collection metadata missing | Set exact library paths, use Live UI to create metadata, close Live before writes |
| Save not verified | Check title, existing ALS path, foreground access and any dialogs; save manually |
| Generated rack sounds wrong | Use native Macro Map mode; verify scaling in a disposable set |

For bug reports include Windows and Live version/edition, LiveMCP commit, tool name, minimal reproducible steps and sanitized error output. Do not attach private sets or credentials. Never force-close Live to resolve a timeout.
