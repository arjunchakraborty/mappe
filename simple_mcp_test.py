#!/usr/bin/env python3
"""
Simple MCP test that bypasses the complex client setup.
"""

import asyncio
import sys
from pathlib import Path

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / "src"))

async def test_direct_mcp():
    """Test MCP connection directly."""
    try:
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        
        print("Testing direct MCP connection...")
        
        # Create server parameters - use the full path to the module
        server_params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "mappe.mcp.pandas_server"],
            env={"PYTHONPATH": str(Path(__file__).parent / "src")}
        )
        
        print("Starting stdio client...")
        async with stdio_client(server_params) as (read, write):
            print("Creating client session...")
            session = ClientSession(read, write)
            
            print("Initializing session...")
            await session.initialize()
            print("✓ Session initialized successfully!")
            
            # Test a simple tool call
            print("Testing tool call...")
            result = await session.call_tool("list_datasets", {})
            print(f"Tool call result: {result}")
            
    except Exception as e:
        print(f"✗ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_direct_mcp())
