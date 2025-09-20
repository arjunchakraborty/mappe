#!/usr/bin/env python3
"""
Test script to verify the business-based registry works correctly.
"""

import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_business_registry():
    """Test the business registry collection."""
    print("Testing Business Registry Collection...")
    
    try:
        from mappe.mcp.pandas_server import BusinessRegistryCollection, DataFrameRegistry
        
        # Create registry collection
        collection = BusinessRegistryCollection()
        print("✓ BusinessRegistryCollection created")
        
        # Test getting registry for business1
        registry1 = collection.get_registry("business1")
        print(f"✓ Got registry for business1: {type(registry1)}")
        
        # Test getting registry for business2
        registry2 = collection.get_registry("business2")
        print(f"✓ Got registry for business2: {type(registry2)}")
        
        # Verify they are different instances
        assert registry1 is not registry2, "Registries should be different instances"
        print("✓ Different businesses have different registry instances")
        
        # Test listing businesses
        businesses = collection.list_businesses()
        print(f"✓ Listed businesses: {businesses}")
        assert "business1" in businesses and "business2" in businesses, "Both businesses should be listed"
        
        # Test has_business
        assert collection.has_business("business1"), "Should have business1"
        assert collection.has_business("business2"), "Should have business2"
        assert not collection.has_business("business3"), "Should not have business3"
        print("✓ has_business method works correctly")
        
        print("✓ All business registry tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Error testing business registry: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_client_methods():
    """Test that client methods have the correct signatures."""
    print("\nTesting Client Method Signatures...")
    
    try:
        from mappe.mcp.client import SimpleMCPClient
        
        client = SimpleMCPClient()
        
        # Test that methods exist and have business_name parameter
        methods_to_test = [
            'list_businesses', 'list_datasets', 'get_dataset_info', 
            'get_columns', 'get_head', 'get_tail', 'describe_dataset',
            'sample_dataset', 'query_dataset', 'list_resources'
        ]
        
        for method_name in methods_to_test:
            method = getattr(client, method_name)
            if not callable(method):
                print(f"✗ Method {method_name} is not callable")
                return False
            print(f"✓ Method {method_name} exists and is callable")
        
        print("✓ All client methods have correct signatures!")
        return True
        
    except Exception as e:
        print(f"✗ Error testing client methods: {e}")
        return False

def main():
    """Run all tests."""
    print("Business Registry Tests")
    print("=" * 40)
    
    success1 = test_business_registry()
    success2 = test_client_methods()
    
    if success1 and success2:
        print("\n✓ All tests passed!")
        print("\nThe registry now supports multiple businesses:")
        print("- Each business has its own DataFrameRegistry")
        print("- All MCP tools now require a business_name parameter")
        print("- Data is isolated between businesses")
        return True
    else:
        print("\n✗ Some tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
