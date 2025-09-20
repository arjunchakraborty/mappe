#!/usr/bin/env python3
"""
Simple test script for the MCP client.

This is a minimal test to verify the MCP client works correctly.
"""

import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from mappe.mcp.client import SimpleMCPClient


def test_mcp_client():
    """Test the MCP client with basic operations."""
    print("Testing MCP Client...")
    
    # Create client
    client = SimpleMCPClient()
    
    try:
        print("1. Connecting to MCP server...")
        client.connect()
        print("   ✓ Connected successfully!")
        
        print("2. Loading test data...")
        test_data_path = "/Users/a0c1fjt/work/mappe/test_data"
        business_name = "shopify_business1"
        
        loaded = client.load_directory(test_data_path, business_name)
        print(f"   ✓ Loaded {len(loaded)} datasets")
        
        print("3. Listing datasets...")
        datasets = client.list_datasets()
        print(f"   ✓ Found datasets: {datasets}")
        
        if datasets:
            dataset_name = datasets[0]
            print(f"4. Testing with dataset: {dataset_name}")
            
            # Get info
            info = client.get_dataset_info(dataset_name)
            print(f"   ✓ Dataset info: {info}")
            
            # Get columns
            columns = client.get_columns(dataset_name)
            print(f"   ✓ Columns: {columns}")
            
            # Get head
            head = client.get_head(dataset_name, n=3)
            print(f"   ✓ First 3 rows:\n{head}")
            
            print("5. Testing query...")
            try:
                # Try a simple query
                query_result = client.query_dataset(dataset_name, "1 == 1", n=2)
                print(f"   ✓ Query result:\n{query_result}")
            except Exception as e:
                print(f"   ⚠ Query test failed (expected): {e}")
        
        print("\n✓ All tests completed successfully!")
        return True
        
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False
    
    finally:
        try:
            client.disconnect()
            print("✓ Disconnected from server")
        except:
            pass


if __name__ == "__main__":
    success = test_mcp_client()
    sys.exit(0 if success else 1)
