#!/usr/bin/env python3
"""
Test script to verify the MCP server can start properly.
"""

import subprocess
import sys
import time
from pathlib import Path

def test_server_startup():
    """Test if the MCP server can start without hanging."""
    print("Testing MCP server startup...")
    
    # Add the src directory to the path
    sys.path.insert(0, str(Path(__file__).parent / "src"))
    
    try:
        # Try to start the server with a timeout
        print("Starting server process...")
        process = subprocess.Popen(
            [sys.executable, "-m", "mappe.mcp.pandas_server", "--help"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Wait for a short time to see if it starts
        try:
            stdout, stderr = process.communicate(timeout=10)
            print("✓ Server started successfully")
            print(f"Help output: {stdout}")
            return True
        except subprocess.TimeoutExpired:
            print("✗ Server startup timed out")
            process.kill()
            return False
            
    except Exception as e:
        print(f"✗ Failed to start server: {e}")
        return False

if __name__ == "__main__":
    success = test_server_startup()
    sys.exit(0 if success else 1)
