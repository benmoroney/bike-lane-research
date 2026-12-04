# chicago-data-mcp

MCP server + CLI for the Chicago Data Portal (data.cityofchicago.org, Socrata SODA API).

Tools: `search_datasets`, `dataset_metadata`, `query_dataset`, `crashes_near`.

## Use
```
pip install "mcp>=2"
claude mcp add chicago-data -- python tools/chicago-data-mcp/server.py
# or CLI:
python tools/chicago-data-mcp/soda.py query crashes "\$select=count(*)&\$where=crash_date>'2025-01-01'"
python tools/chicago-data-mcp/soda.py pending research/   # run queued queries
```
Queued queries: agents write fenced blocks in findings files:

    ```soda 85ca-t3if
    $select=count(*)&$where=...
    ```

## Network
The cloud session needs `data.cityofchicago.org` and `api.us.socrata.com` on its allowed hosts.
Optional: set `SODA_APP_TOKEN` for higher rate limits.
