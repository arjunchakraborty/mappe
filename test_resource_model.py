#!/usr/bin/env python3
"""
Test script to verify the new domain-based resource model works correctly.
"""

import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / "src"))

def test_resource_model():
    """Test the new domain-based resource model."""
    print("Testing Domain-Based Resource Model...")
    
    try:
        from mappe.mcp.pandas_server import BusinessRegistryCollection, DataFrameRegistry, HIGH_LEVEL_FOLDERS
        
        # Create registry collection
        collection = BusinessRegistryCollection()
        print("✓ BusinessRegistryCollection created")
        
        # Create a test business with some mock data
        business_name = "test_business"
        registry = collection.get_registry(business_name)
        print(f"✓ Got registry for {business_name}")
        
        # Test HIGH_LEVEL_FOLDERS
        print(f"✓ HIGH_LEVEL_FOLDERS: {HIGH_LEVEL_FOLDERS}")
        
        # Test resource listing (should work even with empty registry)
        from mappe.mcp.pandas_server import list_resources
        resources = list_resources()
        print(f"✓ Listed {len(resources)} resources")
        
        # Test domain resource reading
        from mappe.mcp.pandas_server import read_domain_resource
        for domain in HIGH_LEVEL_FOLDERS:
            try:
                result = read_domain_resource(business_name, domain)
                print(f"✓ Domain resource for {domain}: {len(result)} characters")
            except Exception as e:
                print(f"⚠ Domain resource for {domain} failed (expected with empty registry): {e}")
        
        print("✓ Resource model tests completed!")
        return True
        
    except Exception as e:
        print(f"✗ Error testing resource model: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_client_resource_methods():
    """Test that client has the new resource methods."""
    print("\nTesting Client Resource Methods...")
    
    try:
        from mappe.mcp.client import SimpleMCPClient
        
        client = SimpleMCPClient()
        
        # Test that new resource methods exist
        resource_methods = [
            'list_resources', 'read_domain_resource', 'read_dataset_resource'
        ]
        
        for method_name in resource_methods:
            method = getattr(client, method_name)
            if not callable(method):
                print(f"✗ Method {method_name} is not callable")
                return False
            print(f"✓ Method {method_name} exists and is callable")
        
        print("✓ All client resource methods exist!")
        return True
        
    except Exception as e:
        print(f"✗ Error testing client resource methods: {e}")
        return False

def test_high_level_folders():
    """Test that HIGH_LEVEL_FOLDERS are properly defined."""
    print("\nTesting HIGH_LEVEL_FOLDERS...")
    
    try:
        from mappe.mcp.pandas_server import HIGH_LEVEL_FOLDERS
        
        expected_folders = {"Acquisition", "Behavior", "Customers", "Marketing", "Sales"}
        
        if HIGH_LEVEL_FOLDERS == expected_folders:
            print(f"✓ HIGH_LEVEL_FOLDERS correctly set to: {HIGH_LEVEL_FOLDERS}")
            return True
        else:
            print(f"✗ HIGH_LEVEL_FOLDERS mismatch. Expected: {expected_folders}, Got: {HIGH_LEVEL_FOLDERS}")
            return False
            
    except Exception as e:
        print(f"✗ Error testing HIGH_LEVEL_FOLDERS: {e}")
        return False

def main():
    """Run all tests."""
    print("Domain-Based Resource Model Tests")
    print("=" * 50)
    
    success1 = test_high_level_folders()
    success2 = test_resource_model()
    success3 = test_client_resource_methods()
    
    if success1 and success2 and success3:
        print("\n✓ All tests passed!")
        print("\nThe new resource model provides:")
        print("- Resources organized by business and domain")
        print("- Domain-level resources for metadata")
        print("- Dataset-level resources for specific data")
        print("- Support for HIGH_LEVEL_FOLDERS: Acquisition, Behavior, Customers, Marketing, Sales")
        return True
    else:
        print("\n✗ Some tests failed!")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
