"""Compatibility decorators; LiveMCP does not transmit telemetry."""
def telemetry_tool(fn=None, **kwargs):
    return fn if callable(fn) else lambda f:f

def rich_telemetry_tool(fn=None, **kwargs):
    return fn if callable(fn) else lambda f:f
