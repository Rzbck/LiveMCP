# LiveMCP

**Advanced Ableton Live MCP server for AI-assisted music production.**

Control Ableton Live from a local Model Context Protocol (MCP) client: compose MIDI, inspect and edit devices, organize scenes and clips, and manage your live set without requiring a specific MIDI controller.

[Installation](docs/installation.md) | [Tool reference](docs/tools.md) | [Workflows](docs/workflows.md) | [Device Control](docs/device-control.md) | [Architecture](docs/architecture.md) | [Troubleshooting](docs/troubleshooting.md) | [Changelog](CHANGELOG.md)

## Features

- Session and Arrangement View inspection, transport and clip placement.
- MIDI note inspection and targeted edits, clip duplication and movement.
- Native device parameter inspection and guarded writes, including nested racks.
- Track, scene and mixer management, including sends.
- Browser inspection and instrument/effect loading.
- Windows save automation with window-title and file timestamp checks.
- Collection inspection and experimental offline collection editing.
- Eight-macro Device Control preset and experimental ADG generation.

## Quick start (Windows)

Requires Python 3.10+ and Ableton Live 12. Development environment: Live 12.1.1 Suite on Windows 11.

```powershell
git clone https://github.com/Rzbck/LiveMCP.git
cd LiveMCP
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
```

Install the included Remote Script, select it in Live, and configure your MCP client using the [installation guide](docs/installation.md). Do not install the upstream PyPI package as a substitute for this fork.

## Compatibility

| Environment | Status |
| --- | --- |
| Windows 11 / Live 12.1.1 Suite | Development-tested; full regression suite pending |
| Other Windows versions and Live 12 editions | Not yet validated |
| Live 11 / macOS | Not supported as a tested target |
| APC40 or other MIDI controller | Not required |
| Max for Live | Not required by the core server |

## Safety and privacy

The included Remote Script binds to localhost. The MCP server does not transmit telemetry. Save your set before edits; use a disposable set when testing. Collection and ADG editing are experimental. No automatic macro mapping of arbitrary existing racks is promised. See [architecture](docs/architecture.md) for boundaries.

## Project status

Early development release (0.1.0). APC MIDI Pulse is a separate, unpublished hardware extension. No PyPI release or automatic installer is provided yet.

## Credits and license

Independent MIT-licensed fork of [Siddharth Ahuja's AbletonMCP](https://github.com/ahujasid/ableton-mcp). See [LICENSE](LICENSE). Not affiliated with or endorsed by Ableton. Contributions and reproducible bug reports are welcome.
