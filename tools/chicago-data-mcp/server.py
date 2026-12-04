"""MCP server exposing the Chicago Data Portal (Socrata SODA API).

Run: python server.py   (stdio transport)
Register with Claude Code:
  claude mcp add chicago-data -- python /path/to/tools/chicago-data-mcp/server.py
"""
import json
from mcp.server.mcpserver import MCPServer
import soda

mcp = MCPServer("chicago-data")

@mcp.tool()
def search_datasets(text: str, limit: int = 10) -> str:
    """Search Chicago Data Portal datasets by keyword. Returns ids, names, update dates."""
    return json.dumps(soda.search(text, limit), indent=1)

@mcp.tool()
def dataset_metadata(dataset_id: str) -> str:
    """Column names/types/descriptions for a dataset id (or alias: crashes, crash_people, crash_vehicles, business_licenses, 311)."""
    return json.dumps(soda.meta(dataset_id), indent=1)

@mcp.tool()
def query_dataset(dataset_id: str, soql: str, limit: int = 1000) -> str:
    """Run a SoQL query. soql may be URL-style params ('$select=...&$where=...&$group=...')
    or a full SoQL statement ('SELECT count(*) WHERE ...'). Prefer server-side aggregation."""
    rows = soda.query(dataset_id, soql, limit=limit)
    return json.dumps(rows[:limit], indent=1)

@mcp.tool()
def crashes_near(lat: float, lon: float, radius_m: int = 400,
                 start: str = "2018-01-01", end: str = "2027-01-01") -> str:
    """Yearly crash totals, injuries, incapacitating injuries and deaths within radius_m of a point."""
    q = ("$select=date_extract_y(crash_date) as yr, count(*) as crashes, "
         "sum(injuries_total) as injuries, sum(injuries_incapacitating) as serious, "
         "sum(injuries_fatal) as deaths"
         f"&$where=within_circle(location,{lat},{lon},{radius_m}) and crash_date between '{start}' and '{end}'"
         "&$group=yr&$order=yr")
    return json.dumps(soda.query("crashes", q), indent=1)

if __name__ == "__main__":
    mcp.run()
