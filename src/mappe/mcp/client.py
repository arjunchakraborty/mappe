"""
MCP Client for testing the pandas server.

This client provides a convenient interface to interact with the MCP pandas server,
allowing you to load datasets, query them, and access resources.
"""

import asyncio
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError as e:
    print(f"Error importing MCP client libraries: {e}")
    print("Please install with: pip install mcp")
    sys.exit(1)


class PandasMCPClient:
    """Client for interacting with the pandas MCP server."""
    
    def __init__(self, server_command: List[str] = None):
        """
        Initialize the MCP client.
        
        Args:
            server_command: Command to start the MCP server. If None, uses default.
        """
        if server_command is None:
            # Default command to start the pandas server
            self.server_command = [
                sys.executable, "-m", "mappe.mcp.pandas_server"
            ]
        else:
            self.server_command = server_command
        
        self.session: Optional[ClientSession] = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        await self.connect()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.disconnect()
    
    async def connect(self):
        """Connect to the MCP server."""
        try:
            # Create parameters for the stdio client
            print(f"[DEBUG] Creating stdio parameters - command: {self.server_command[0]}, args: {self.server_command[1:]}")
            server_params = StdioServerParameters(
                command=self.server_command[0],  # Python executable
                args=self.server_command[1:],    # Module and arguments
                env=None                         # Use current environment
            )
            
            # Establish stdio communication channel (this manages the subprocess internally)
            print("[DEBUG] Creating stdio client connection...")
            print("[DEBUG] This will start the MCP server subprocess automatically...")
            
            # Use a timeout for the connection to avoid hanging
            import asyncio
            try:
                async with asyncio.timeout(30):  # 30 second timeout
                    async with stdio_client(server_params) as (read, write):
                        print("[DEBUG] stdio client created, read/write streams available")
                        
                        # Create MCP session
                        print("[DEBUG] Creating MCP ClientSession with read/write streams...")
                        self.session = ClientSession(read, write)
                        print("[DEBUG] MCP ClientSession created")
                        
                        # Initialize the session with timeout
                        print("[DEBUG] Initializing MCP session - performing handshake...")
                        print("[DEBUG] This may take a moment as the server starts up...")
                        
                        init_result = await self.session.initialize()
                        print(f"[DEBUG] MCP initialization complete: {init_result}")
                        print("[DEBUG] Available tools and resources discovered")
                        print("✓ MCP connection established successfully!")
                        
            except asyncio.TimeoutError:
                print("✗ Connection timed out after 30 seconds")
                raise RuntimeError("MCP connection timed out - server may not be responding")
                
        except Exception as e:
            print(f"✗ Failed to connect to MCP server: {e}")
            print(f"[DEBUG] Exception type: {type(e).__name__}")
            print(f"[DEBUG] Exception details: {str(e)}")
            raise
    
    async def disconnect(self):
        """Disconnect from the MCP server."""
        print("[DEBUG] Starting disconnect process...")
        
        # Close the MCP session first
        if self.session:
            print("[DEBUG] Closing MCP session...")
            await self.session.close()
            print("[DEBUG] MCP session closed")
            self.session = None
        else:
            print("[DEBUG] No MCP session to close")
        
        # Note: stdio_client manages the subprocess internally, so we don't need to terminate it manually
        print("[DEBUG] stdio_client will handle server process cleanup automatically")
        print("✓ Disconnected successfully")
    
    async def call_tool(self, name: str, arguments: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Call a tool on the MCP server.
        
        This method sends a tool call request to the MCP server and waits for the response.
        The server will execute the corresponding function (like load_dir, list_datasets, etc.)
        and return the results.
        
        Args:
            name: Name of the tool to call (e.g., 'load_dir', 'list_datasets')
            arguments: Arguments to pass to the tool (e.g., {'path': '/data', 'business_name': 'test'})
            
        Returns:
            Tool result containing the response data
        """
        if not self.session:
            raise RuntimeError("Not connected to server. Call connect() first.")
        
        if arguments is None:
            arguments = {}
        
        print(f"[DEBUG] Calling tool '{name}' with arguments: {arguments}")
        print(f"[DEBUG] Sending tool call request to MCP server...")
        
        # Send tool call request to MCP server via stdio
        # The server will execute the corresponding function and return results
        result = await self.session.call_tool(name, arguments)
        
        print(f"[DEBUG] Tool call completed, received response")
        print(f"[DEBUG] Response type: {type(result)}")
        if hasattr(result, 'content') and result.content:
            print(f"[DEBUG] Response has {len(result.content)} content items")
        else:
            print(f"[DEBUG] Response has no content")
        
        return result
    
    # Tool methods
    async def load_directory(self, path: str, business_name: str = None) -> Dict[str, Dict[str, str]]:
        """
        Load all supported files from a directory.
        
        Args:
            path: Directory path to load from
            business_name: Optional business name for the data
            
        Returns:
            Dictionary mapping dataset names to their metadata
        """
        args = {"path": path}
        if business_name:
            args["business_name"] = business_name
        
        result = await self.call_tool("load_dir", args)
        return result.content[0].text if result.content else {}
    
    async def list_businesses(self) -> List[str]:
        """
        List all business names that have data loaded.
        
        Returns:
            List of business names
        """
        result = await self.call_tool("list_businesses")
        return json.loads(result.content[0].text) if result.content else []

    async def list_datasets(self, business_name: str) -> List[str]:
        """
        List all loaded datasets for a specific business.
        
        Args:
            business_name: Name of the business
            
        Returns:
            List of dataset names
        """
        result = await self.call_tool("list_datasets", {"business_name": business_name})
        return json.loads(result.content[0].text) if result.content else []
    
    async def get_dataset_info(self, name: str, business_name: str) -> Dict[str, str]:
        """
        Get information about a specific dataset.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            
        Returns:
            Dataset metadata
        """
        result = await self.call_tool("info", {"name": name, "business_name": business_name})
        return json.loads(result.content[0].text) if result.content else {}
    
    async def get_columns(self, name: str, business_name: str) -> List[str]:
        """
        Get column names for a dataset.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            
        Returns:
            List of column names
        """
        result = await self.call_tool("columns", {"name": name, "business_name": business_name})
        return json.loads(result.content[0].text) if result.content else []
    
    async def get_head(self, name: str, business_name: str, n: int = 20) -> str:
        """
        Get the first n rows of a dataset as CSV.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            n: Number of rows to return
            
        Returns:
            CSV string of the first n rows
        """
        result = await self.call_tool("head", {"name": name, "business_name": business_name, "n": n})
        return result.content[0].text if result.content else ""
    
    async def get_tail(self, name: str, business_name: str, n: int = 20) -> str:
        """
        Get the last n rows of a dataset as CSV.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            n: Number of rows to return
            
        Returns:
            CSV string of the last n rows
        """
        result = await self.call_tool("tail", {"name": name, "business_name": business_name, "n": n})
        return result.content[0].text if result.content else ""
    
    async def describe_dataset(self, name: str, business_name: str, include_all: bool = True) -> str:
        """
        Get statistical description of a dataset.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            include_all: Whether to include all column types
            
        Returns:
            CSV string of the description
        """
        result = await self.call_tool("describe", {"name": name, "business_name": business_name, "include_all": include_all})
        return result.content[0].text if result.content else ""
    
    async def sample_dataset(self, name: str, business_name: str, n: int = 10, random_state: Optional[int] = None) -> str:
        """
        Get a random sample from a dataset.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            n: Number of rows to sample
            random_state: Random seed for reproducibility
            
        Returns:
            CSV string of the sample
        """
        args = {"name": name, "business_name": business_name, "n": n}
        if random_state is not None:
            args["random_state"] = random_state
        
        result = await self.call_tool("sample", args)
        return result.content[0].text if result.content else ""
    
    async def query_dataset(self, name: str, business_name: str, expr: str, n: int = 50) -> str:
        """
        Query a dataset using pandas query syntax.
        
        Args:
            name: Dataset name
            business_name: Name of the business
            expr: Query expression
            n: Maximum number of rows to return
            
        Returns:
            CSV string of the query results
        """
        result = await self.call_tool("query", {"name": name, "business_name": business_name, "expr": expr, "n": n})
        return result.content[0].text if result.content else ""
    
    async def list_resources(self) -> List[Dict[str, Any]]:
        """
        List all available resources organized by business and domain.
        
        Returns:
            List of resource information
        """
        result = await self.call_tool("list_resources")
        return json.loads(result.content[0].text) if result.content else []
    
    async def read_domain_resource(self, business_name: str, domain: str) -> str:
        """
        Read a domain-level resource (metadata about all datasets in the domain).
        
        Args:
            business_name: Name of the business
            domain: Domain name (one of HIGH_LEVEL_FOLDERS)
            
        Returns:
            JSON string with domain metadata
        """
        result = await self.call_tool("read_domain_resource", {"business_name": business_name, "domain": domain})
        return result.content[0].text if result.content else ""
    
    async def read_dataset_resource(self, business_name: str, domain: str, dataset_name: str) -> str:
        """
        Read a specific dataset resource as CSV.
        
        Args:
            business_name: Name of the business
            domain: Domain name (one of HIGH_LEVEL_FOLDERS)
            dataset_name: Name of the dataset
            
        Returns:
            CSV string of the dataset
        """
        result = await self.call_tool("read_dataset_resource", {
            "business_name": business_name, 
            "domain": domain, 
            "dataset_name": dataset_name
        })
        return result.content[0].text if result.content else ""
    
    async def read_resource(self, business_name: str) -> str:
        """
        Read a resource by business name.
        
        Args:
            business_name: Business name for the resource
            
        Returns:
            Resource content as CSV
        """
        result = await self.call_tool("read_resource", {"business_name": business_name})
        return result.content[0].text if result.content else ""


class SimpleMCPClient:
    """
    Simplified MCP client that doesn't require async/await.
    
    This is a wrapper around PandasMCPClient that handles the async operations
    internally and provides a synchronous interface.
    """
    
    def __init__(self, server_command: List[str] = ["/users/a0c1fjt/work/mappe/.venv/bin/python", "mappe/mcp/pandas_server.py"]):
        """Initialize the simple client."""
        self.client = PandasMCPClient(server_command)
        self._loop = None
    
    def _get_loop(self):
        """Get or create event loop."""
        if self._loop is None or self._loop.is_closed():
            self._loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self._loop)
        return self._loop
    
    def connect(self):
        """Connect to the MCP server."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.connect())

    
    def connect_http(self, base_url: str = "http://127.0.0.1:6274?MCP_PROXY_AUTH_TOKEN=9d8f00f5af6d1a0548909d7314a32a02a8929b378915957d98d3abad0bff93f9#auth", client_name: str = "mappe-client", headers: dict | None = None):
        loop = self._get_loop()

        async def _connect():
            async with sse_client(base_url, client_name=client_name, headers=headers or {}) as (read, write):
                self.client.session = ClientSession(read, write)
                await self.client.session.initialize()

        return loop.run_until_complete(_connect())
    
    def disconnect(self):
        """Disconnect from the MCP server."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.disconnect())
    
    def load_directory(self, path: str, business_name: str = None) -> Dict[str, Dict[str, str]]:
        """Load all supported files from a directory."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.load_directory(path, business_name))
    
    def list_businesses(self) -> List[str]:
        """List all business names that have data loaded."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.list_businesses())
    
    def list_datasets(self, business_name: str) -> List[str]:
        """List all loaded datasets for a specific business."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.list_datasets(business_name))
    
    def get_dataset_info(self, name: str, business_name: str) -> Dict[str, str]:
        """Get information about a specific dataset."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.get_dataset_info(name, business_name))
    
    def get_columns(self, name: str, business_name: str) -> List[str]:
        """Get column names for a dataset."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.get_columns(name, business_name))
    
    def get_head(self, name: str, business_name: str, n: int = 20) -> str:
        """Get the first n rows of a dataset as CSV."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.get_head(name, business_name, n))
    
    def get_tail(self, name: str, business_name: str, n: int = 20) -> str:
        """Get the last n rows of a dataset as CSV."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.get_tail(name, business_name, n))
    
    def describe_dataset(self, name: str, business_name: str, include_all: bool = True) -> str:
        """Get statistical description of a dataset."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.describe_dataset(name, business_name, include_all))
    
    def sample_dataset(self, name: str, business_name: str, n: int = 10, random_state: Optional[int] = None) -> str:
        """Get a random sample from a dataset."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.sample_dataset(name, business_name, n, random_state))
    
    def query_dataset(self, name: str, business_name: str, expr: str, n: int = 50) -> str:
        """Query a dataset using pandas query syntax."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.query_dataset(name, business_name, expr, n))
    
    def list_resources(self) -> List[Dict[str, Any]]:
        """List all available resources organized by business and domain."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.list_resources())
    
    def read_domain_resource(self, business_name: str, domain: str) -> str:
        """Read a domain-level resource (metadata about all datasets in the domain)."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.read_domain_resource(business_name, domain))
    
    def read_dataset_resource(self, business_name: str, domain: str, dataset_name: str) -> str:
        """Read a specific dataset resource as CSV."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.read_dataset_resource(business_name, domain, dataset_name))
    
    def read_resource(self, business_name: str) -> str:
        """Read a resource by business name."""
        loop = self._get_loop()
        return loop.run_until_complete(self.client.read_resource(business_name))


# Convenience function for quick testing
def create_client(server_command: List[str] = None) -> SimpleMCPClient:
    """
    Create a simple MCP client for testing.
    
    Args:
        server_command: Command to start the MCP server
        
    Returns:
        SimpleMCPClient instance
    """
    return SimpleMCPClient()
