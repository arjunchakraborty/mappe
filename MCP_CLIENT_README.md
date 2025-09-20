# MCP Client for PDF2Vec Pandas Server

This directory contains a client for testing the MCP (Model Context Protocol) pandas server that's part of the PDF2Vec project.

## Files

- `src/mappe/mcp/client.py` - Main MCP client implementation
- `src/mappe/mcp/demo_client.py` - Comprehensive demo script
- `test_mcp_client.py` - Simple test script
- `test_data/shopify_business1/` - Sample test data files

## Quick Start

### 1. Install Dependencies

Make sure you have the required dependencies installed:

```bash
pip install mcp pandas
```

### 2. Run the Simple Test

```bash
python test_mcp_client.py
```

### 3. Run the Full Demo

```bash
python src/mappe/mcp/demo_client.py
```

## Client Usage

### Basic Usage

```python
from mappe.mcp.client import SimpleMCPClient

# Create client
client = SimpleMCPClient()

# Connect to server
client.connect()

# Load data from directory
loaded = client.load_directory("/path/to/data", "business_name")

# List loaded datasets
datasets = client.list_datasets()

# Get dataset information
info = client.get_dataset_info("dataset_name")

# Get first few rows
head = client.get_head("dataset_name", n=10)

# Query data
result = client.query_dataset("dataset_name", "column > 100", n=50)

# Disconnect
client.disconnect()
```

### Async Usage

```python
import asyncio
from mappe.mcp.client import PandasMCPClient

async def main():
    async with PandasMCPClient() as client:
        # Use client here
        datasets = await client.list_datasets()
        print(datasets)

asyncio.run(main())
```

## Available Methods

### Data Loading
- `load_directory(path, business_name)` - Load all supported files from a directory
- `list_datasets()` - List all loaded datasets

### Dataset Information
- `get_dataset_info(name)` - Get metadata about a dataset
- `get_columns(name)` - Get column names
- `describe_dataset(name, include_all=True)` - Get statistical description

### Data Access
- `get_head(name, n=20)` - Get first n rows as CSV
- `get_tail(name, n=20)` - Get last n rows as CSV
- `sample_dataset(name, n=10, random_state=None)` - Get random sample
- `query_dataset(name, expr, n=50)` - Query using pandas syntax

### Resources
- `list_resources()` - List available resources
- `read_resource(business_name)` - Read resource content

## Supported File Formats

The MCP server supports the following file formats:
- CSV (`.csv`)
- TSV (`.tsv`) 
- JSON (`.json`)
- Parquet (`.parquet`)

## Test Data

The `test_data/shopify_business1/` directory contains sample files:
- `customers.csv` - Customer information
- `orders.json` - Order data
- `products.csv` - Product catalog
- `sales_summary.tsv` - Monthly sales summary

## Error Handling

The client includes comprehensive error handling:
- Connection errors
- Invalid dataset names
- Query syntax errors
- File loading errors

## Troubleshooting

### Common Issues

1. **Import Error**: Make sure you have the `mcp` package installed
2. **Connection Failed**: Ensure the MCP server is running
3. **File Not Found**: Check that test data paths are correct
4. **Query Errors**: Verify pandas query syntax

### Debug Mode

For more detailed error information, you can modify the client to print debug information or catch specific exceptions.

## Server Configuration

The MCP server can be configured with command line arguments:

```bash
python -m mappe.mcp.pandas_server --data-dir /path/to/data --business-name my_business
```

Environment variables:
- `MAPPE_MCP_DATA_DIR` - Default data directory
