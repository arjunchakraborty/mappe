#!/usr/bin/env python3
"""
Mock test to verify the MCP client logic without requiring a real server.
"""

import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_client_creation():
    """Test that the client can be created without errors."""
    print("Testing MCP client creation...")
    
    try:
        from mappe.mcp.client import SimpleMCPClient, PandasMCPClient
        
        # Test SimpleMCPClient
        print("Creating SimpleMCPClient...")
        client = SimpleMCPClient()
        print(f"✓ SimpleMCPClient created with command: {client.client.server_command}")
        
        # Test PandasMCPClient
        print("Creating PandasMCPClient...")
        async_client = PandasMCPClient()
        print(f"✓ PandasMCPClient created with command: {async_client.server_command}")
        
        # Test with custom command
        custom_command = ["python", "-c", "print('hello')"]
        custom_client = SimpleMCPClient(custom_command)
        print(f"✓ Custom client created with command: {custom_client.client.server_command}")
        
        print("✓ All client creation tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Error creating clients: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_client_methods():
    """Test that client methods exist and are callable."""
    print("\nTesting client methods...")
    
    try:
        from mappe.mcp.client import SimpleMCPClient
        
        client = SimpleMCPClient()
        
        # Check that all expected methods exist
        expected_methods = [
            'connect', 'disconnect', 'load_directory', 'list_datasets',
            'get_dataset_info', 'get_columns', 'get_head', 'get_tail',
            'describe_dataset', 'sample_dataset', 'query_dataset',
            'list_resources', 'read_resource'
        ]
        
        for method_name in expected_methods:
            if hasattr(client, method_name):
                method = getattr(client, method_name)
                if callable(method):
                    print(f"✓ Method '{method_name}' exists and is callable")
                else:
                    print(f"✗ Method '{method_name}' exists but is not callable")
                    return False
            else:
                print(f"✗ Method '{method_name}' does not exist")
                return False
        
        print("✓ All expected methods exist and are callable!")
        return True
        
    except Exception as e:
        print(f"✗ Error testing methods: {e}")
        return False

def main():
    """Run all tests."""
    print("MCP Client Mock Tests")
    print("=" * 40)
    
    success1 = test_client_creation()
    success2 = test_client_methods()
    
    if success1 and success2:
        print("\n✓ All tests passed!")
        print("\nNote: To test actual MCP communication, you need to:")
        print("1. Install dependencies: pip install pandas mcp")
        print("2. Run: python test_mcp_client.py")
        return True
    else:
        print("\n✗ Some tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
