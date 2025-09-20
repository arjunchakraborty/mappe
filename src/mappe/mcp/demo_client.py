#!/usr/bin/env python3
"""
Demo script for testing the MCP pandas server client.

This script demonstrates how to use the MCP client to interact with the pandas server,
including loading data, querying datasets, and accessing resources.
"""

import json
import sys
from pathlib import Path

# Add the src directory to the path so we can import our modules
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from mappe.mcp.client import SimpleMCPClient, create_client


def print_separator(title: str):
    """Print a visual separator with title."""
    print("\n" + "="*60)
    print(f" {title}")
    print("="*60)


def print_csv_preview(csv_data: str, max_lines: int = 10):
    """Print a preview of CSV data."""
    lines = csv_data.strip().split('\n')
    for i, line in enumerate(lines[:max_lines]):
        print(line)
    if len(lines) > max_lines:
        print(f"... ({len(lines) - max_lines} more lines)")


def demo_basic_operations():
    """Demonstrate basic MCP client operations."""
    print_separator("BASIC OPERATIONS DEMO")
    
    # Create client
    print("Creating MCP client...")
    client = create_client()
    
    try:
        # Connect to server
        print("Connecting to MCP server...")
        client.connect()
        print("✓ Connected successfully!")
        
        # Load test data
        print("\nLoading test data from directory...")
        test_data_path = "/Users/a0c1fjt/work/mappe/data/Avalon_Sunshine"
        business_name = "Avalon_Sunshine"
        
        loaded_datasets = client.load_directory(test_data_path, business_name)
        print(f"✓ Loaded {len(loaded_datasets)} datasets:")
        for name, info in loaded_datasets.items():
            if "error" not in info:
                print(f"  - {name}: {info['format']} ({info['rows']} rows, {info['cols']} columns)")
            else:
                print(f"  - {name}: ERROR - {info['error']}")
        
        client.read_domain_resource('Avalon_Subshine', 'Sales')

        # List all datasets
        print("\nListing all datasets...")
        datasets = client.list_datasets()
        print(f"✓ Found {len(datasets)} datasets: {datasets}")
        
        return client, datasets
        
    except Exception as e:
        print(f"✗ Error during basic operations: {e}")
        return None, []


def demo_dataset_exploration(client, datasets):
    """Demonstrate dataset exploration features."""
    if not client or not datasets:
        print("Skipping dataset exploration - no client or datasets available")
        return
    
    print_separator("DATASET EXPLORATION DEMO")
    
    for dataset_name in datasets[:2]:  # Test with first 2 datasets
        print(f"\n--- Exploring dataset: {dataset_name} ---")
        
        try:
            # Get dataset info
            info = client.get_dataset_info(dataset_name)
            print(f"Info: {json.dumps(info, indent=2)}")
            
            # Get columns
            columns = client.get_columns(dataset_name)
            print(f"Columns: {columns}")
            
            # Get head (first few rows)
            print(f"\nFirst 5 rows of {dataset_name}:")
            head_data = client.get_head(dataset_name, n=5)
            print_csv_preview(head_data, max_lines=6)
            
            # Get tail (last few rows)
            print(f"\nLast 3 rows of {dataset_name}:")
            tail_data = client.get_tail(dataset_name, n=3)
            print_csv_preview(tail_data, max_lines=4)
            
            # Get statistical description
            print(f"\nStatistical description of {dataset_name}:")
            desc_data = client.describe_dataset(dataset_name)
            print_csv_preview(desc_data, max_lines=15)
            
            # Get random sample
            print(f"\nRandom sample from {dataset_name}:")
            sample_data = client.sample_dataset(dataset_name, n=3, random_state=42)
            print_csv_preview(sample_data, max_lines=4)
            
        except Exception as e:
            print(f"✗ Error exploring {dataset_name}: {e}")


def demo_querying(client, datasets):
    """Demonstrate dataset querying features."""
    if not client or not datasets:
        print("Skipping querying demo - no client or datasets available")
        return
    
    print_separator("QUERYING DEMO")
    
    # Find a dataset with numeric columns for querying
    queryable_dataset = None
    for dataset_name in datasets:
        try:
            columns = client.get_columns(dataset_name)
            # Look for datasets with numeric-like columns
            if any(col in ['price', 'total_amount', 'quantity', 'customer_id', 'product_id'] for col in columns):
                queryable_dataset = dataset_name
                break
        except:
            continue
    
    if not queryable_dataset:
        print("No suitable dataset found for querying demo")
        return
    
    print(f"Using dataset: {queryable_dataset}")
    
    try:
        # Test different types of queries
        queries = [
            ("price > 100", "Products with price > $100"),
            ("total_amount < 50", "Orders with total < $50"),
            ("quantity >= 2", "Items with quantity >= 2"),
            ("status == 'active'", "Active customers"),
        ]
        
        for query_expr, description in queries:
            print(f"\n--- {description} ---")
            print(f"Query: {query_expr}")
            try:
                result = client.query_dataset(queryable_dataset, query_expr, n=5)
                print_csv_preview(result, max_lines=6)
            except Exception as e:
                print(f"Query failed: {e}")
    
    except Exception as e:
        print(f"✗ Error during querying: {e}")


def demo_resources(client):
    """Demonstrate resource access features."""
    if not client:
        print("Skipping resources demo - no client available")
        return
    
    print_separator("RESOURCES DEMO")
    
    try:
        # List resources
        print("Listing available resources...")
        resources = client.list_resources()
        print(f"✓ Found {len(resources)} resources:")
        for resource in resources:
            print(f"  - {resource.get('name', 'Unknown')}: {resource.get('description', 'No description')}")
        
        # Try to read a resource
        if resources:
            print(f"\nReading resource: {resources[0].get('name', 'Unknown')}")
            try:
                resource_data = client.read_resource("shopify_business1")
                print_csv_preview(resource_data, max_lines=10)
            except Exception as e:
                print(f"Resource read failed: {e}")
    
    except Exception as e:
        print(f"✗ Error during resources demo: {e}")


def demo_error_handling(client):
    """Demonstrate error handling."""
    if not client:
        print("Skipping error handling demo - no client available")
        return
    
    print_separator("ERROR HANDLING DEMO")
    
    try:
        # Try to access non-existent dataset
        print("Testing access to non-existent dataset...")
        try:
            info = client.get_dataset_info("non_existent_dataset")
            print(f"Unexpected success: {info}")
        except Exception as e:
            print(f"✓ Expected error for non-existent dataset: {e}")
        
        # Try invalid query
        print("\nTesting invalid query...")
        try:
            result = client.query_dataset("customers", "invalid_syntax_query", n=5)
            print(f"Unexpected success: {result}")
        except Exception as e:
            print(f"✓ Expected error for invalid query: {e}")
        
        # Try to load non-existent directory
        print("\nTesting load of non-existent directory...")
        try:
            result = client.load_directory("/non/existent/path", "test")
            print(f"Unexpected success: {result}")
        except Exception as e:
            print(f"✓ Expected error for non-existent directory: {e}")
    
    except Exception as e:
        print(f"✗ Error during error handling demo: {e}")


def main():
    """Main demo function."""
    print("MCP Pandas Server Client Demo")
    print("This demo will test the MCP client with the pandas server")
    
    try:
        # Basic operations
        client, datasets = demo_basic_operations()
        
        if client and datasets:
            # Dataset exploration
            demo_dataset_exploration(client, datasets)
            
            # Querying
            demo_querying(client, datasets)
            
            # Resources
            demo_resources(client)
            
            # Error handling
            demo_error_handling(client)
            
            print_separator("DEMO COMPLETED SUCCESSFULLY")
            print("✓ All demos completed!")
        
        else:
            print_separator("DEMO FAILED")
            print("✗ Could not establish connection or load data")
    
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
    except Exception as e:
        print(f"\n\nDemo failed with error: {e}")
    finally:
        # Clean up
        if 'client' in locals():
            try:
                client.disconnect()
                print("\n✓ Disconnected from server")
            except:
                pass


if __name__ == "__main__":
    main()
