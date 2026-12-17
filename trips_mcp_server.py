# trips_mcp_server.py   (mcp 2.x)
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("trips-ops")

# TOOL: the model decides when to call it
@mcp.tool()
def get_trip_status(trip_id: str) -> str:
    """Get the current status of a trip by its id (e.g. 'TRIP-1001')."""
    fake_db = {"TRIP-1001": "active, last update 5 min ago"}
    return fake_db.get(trip_id, "trip not found")

# RESOURCE: read-only data the app can add to context
@mcp.resource("trips://status-guide")
def status_guide() -> str:
    return "Statuses: created -> active -> closed. 'cancelled' can happen any time before closed."

# PROMPT: a reusable template the user picks
@mcp.prompt()
def investigate_trip(trip_id: str) -> str:
    return f"Check alerts and route for trip {trip_id}, then explain any incident with times and places."

if __name__ == "__main__":
    mcp.run(transport="stdio")