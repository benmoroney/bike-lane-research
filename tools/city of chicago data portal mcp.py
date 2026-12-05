import os
import json
import urllib.parse
import urllib.request
from mcp.server.fastmcp import FastMCP
from sodapy import Socrata

# Initialize the FastMCP server with a descriptive name
mcp = FastMCP("Chicago Data Portal Advanced")

def _fetch_json(url: str) -> dict:
    """Helper to fetch and parse JSON from a URL."""
    req = urllib.request.Request(url, headers={'User-Agent': 'Claude-MCP-Agent/1.0'})
    with urllib.request.urlopen(req) as response:
        return json.loads(response.read().decode('utf-8'))

@mcp.tool()
def search_chicago_datasets(search_term: str, category: str = None, limit: int = 10) -> list[dict]:
    """
    Search the City of Chicago Data Portal for available datasets.
    ALWAYS use this first to find the 8-character dataset_id (e.g., 'ijzp-q8t2').
    
    Args:
        search_term: Keywords to search for (e.g., "crimes", "potholes", "salaries")
        category: Optional domain category (e.g., "Public Safety", "Sanitation", "Administration")
        limit: Max results to return (default 10)
    """
    encoded_query = urllib.parse.quote(search_term)
    url = f"https://api.us.socrata.com/api/catalog/v1?domains=data.cityofchicago.org&search_context=data.cityofchicago.org&q={encoded_query}&limit={limit}"
    
    if category:
        url += f"&categories={urllib.parse.quote(category)}"
        
    try:
        data = _fetch_json(url)
        results = []
        for item in data.get("results", []):
            resource = item.get("resource", {})
            results.append({
                "dataset_id": resource.get("id"),
                "name": resource.get("name"),
                "description": resource.get("description", "")[:200] + "...",
                "update_frequency": resource.get("update_frequency", "unknown"),
                "records_count": resource.get("page_views", {}).get("page_views_total", 0), # proxy for popularity
                "url": item.get("permalink")
            })
        return results
    except Exception as e:
        return [{"error": f"Failed to search catalog: {str(e)}"}]

@mcp.tool()
def get_dataset_schema(dataset_id: str) -> dict:
    """
    CRITICAL: Use this BEFORE writing a SoQL query!
    Fetches the exact column names, data types, and field descriptions for a specific dataset.
    Without this, you will likely guess the wrong column names and your queries will fail.
    
    Args:
        dataset_id: The 8-character ID (e.g., 'ijzp-q8t2')
    """
    url = f"https://data.cityofchicago.org/api/views/{dataset_id}.json"
    try:
        data = _fetch_json(url)
        
        columns = []
        for col in data.get("columns", []):
            # Ignore internal Socrata metadata columns that start with ':'
            if not col.get("fieldName", "").startswith(":"):
                columns.append({
                    "field_name": col.get("fieldName"),
                    "data_type": col.get("dataTypeName"),
                    "human_name": col.get("name"),
                    "description": col.get("description", "No description provided.")
                })
                
        return {
            "dataset_name": data.get("name"),
            "category": data.get("category"),
            "rows_updated_at": data.get("rowsUpdatedAt"),
            "columns": columns
        }
    except Exception as e:
        return {"error": f"Failed to fetch schema: {str(e)}"}

@mcp.tool()
def execute_soql_query(dataset_id: str, select: str = "*", where: str = None, group: str = None, order: str = None, limit: int = 100) -> list[dict]:
    """
    Execute a highly granular Socrata Query Language (SoQL) request.
    Use this for aggregations (COUNT, SUM), precise filtering, and sorting.
    
    Args:
        dataset_id: The 8-character ID.
        select: Columns to return or aggregations (e.g., "primary_type, COUNT(*) as count").
        where: Filtering logic (e.g., "year = '2023' AND arrest = true"). Use single quotes for strings.
        group: Group by clause for aggregations (e.g., "primary_type").
        order: Sort order (e.g., "count DESC").
        limit: Max rows to return. Keep under 500 to avoid LLM context limits.
    """
    token = os.getenv("SOCRATA_APP_TOKEN")
    client = Socrata("data.cityofchicago.org", token)
    
    # Build kwargs dynamically based on provided arguments
    kwargs = {"limit": limit}
    if select and select != "*": kwargs["select"] = select
    if where: kwargs["where"] = where
    if group: kwargs["group"] = group
    if order: kwargs["order"] = order
    
    try:
        results = client.get(dataset_id, **kwargs)
        return results
    except Exception as e:
        return [{"error": f"SoQL execution failed: {str(e)}. Did you check the schema first to ensure column names are correct?"}]

@mcp.tool()
def get_recent_records(dataset_id: str, limit: int = 10) -> list[dict]:
    """
    Quickly fetch the most recent records from a dataset without needing to write SoQL.
    Useful for getting a quick sample of the data.
    
    Args:
        dataset_id: The 8-character ID.
        limit: Number of records to return.
    """
    token = os.getenv("SOCRATA_APP_TOKEN")
    client = Socrata("data.cityofchicago.org", token)
    
    try:
        # Most Chicago datasets have a system column for creation date, but we fallback to just limit
        return client.get(dataset_id, limit=limit)
    except Exception as e:
        return [{"error": str(e)}]

if __name__ == "__main__":
    mcp.run()