# tools/registry.py
"""
Tool Registry for the AI Workflow Agent.

The registry is a central place to:
1. Register available tools
2. Look up tools by name
3. Get all tools for LLM context
4. Validate that tools match allowed actions

Think of it like a phone book for tools - you look up a name,
and it gives you the tool to use.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import Tool, ToolResult


class ToolRegistry:
    """
    Central registry for all available tools.
    
    Usage:
        registry = ToolRegistry()
        registry.register(ReadFileTool())
        registry.register(CalculatorTool())
        
        # Get a tool by name
        tool = registry.get("read_file")
        result = tool({"path": "file.txt"})
        
        # List all tools
        for name in registry.list_tools():
            print(name)
    """
    
    def __init__(self):
        """Initialize an empty registry."""
        self._tools = {}  # name -> Tool instance
    
    def register(self, tool):
        """
        Register a tool in the registry.
        
        Args:
            tool: A Tool instance to register
            
        Raises:
            TypeError: If tool is not a Tool instance
            ValueError: If tool name is already registered
        """
        # Validate it's a Tool
        if not isinstance(tool, Tool):
            raise TypeError(f"Expected Tool instance, got {type(tool)}")
        
        name = tool.name
        
        # Check for duplicates
        if name in self._tools:
            raise ValueError(f"Tool '{name}' is already registered")
        
        self._tools[name] = tool
    
    def get(self, name):
        """
        Get a tool by name.
        
        Args:
            name: The tool name (e.g., "read_file")
            
        Returns:
            The Tool instance, or None if not found
        """
        return self._tools.get(name)
    
    def has(self, name):
        """Check if a tool is registered."""
        return name in self._tools
    
    def list_tools(self):
        """Get list of all registered tool names."""
        return list(self._tools.keys())
    
    def get_all_tools(self):
        """Get all registered Tool instances."""
        return list(self._tools.values())
    
    def get_schemas(self):
        """
        Get schemas for all tools (useful for LLM context).
        
        Returns:
            List of tool schema dictionaries
        """
        return [tool.get_schema() for tool in self._tools.values()]
    
    def execute(self, tool_name, params):
        """
        Execute a tool by name with given parameters.
        
        This is the main entry point for the Executor.
        
        Args:
            tool_name: Name of the tool to execute
            params: Parameters to pass to the tool
            
        Returns:
            ToolResult from the tool execution
        """
        tool = self.get(tool_name)
        
        if tool is None:
            return ToolResult(
                success=False,
                output=None,
                error=f"Unknown tool: {tool_name}"
            )
        
        # Execute the tool
        return tool(params)
    
    def __len__(self):
        """Number of registered tools."""
        return len(self._tools)
    
    def __repr__(self):
        return f"ToolRegistry({len(self)} tools: {self.list_tools()})"


# ============================================================
# DEFAULT REGISTRY
# ============================================================
# We'll create a default registry with all built-in tools

_default_registry = None

def get_default_registry():
    """
    Get the default registry with all built-in tools.
    
    This is a singleton - the same registry is returned each time.
    """
    global _default_registry
    
    if _default_registry is None:
        _default_registry = create_default_registry()
    
    return _default_registry


def create_default_registry():
    """
    Create a new registry with all built-in tools.
    
    Returns a fresh registry (not the singleton).
    """
    # Import tools here to avoid circular imports
    from tools.file_tools import ReadFileTool, WriteFileTool, ListFilesTool
    from tools.calculator import CalculatorTool
    from tools.web_tools import WebSearchTool, SendEmailTool, CallApiTool
    
    registry = ToolRegistry()
    
    # Register all built-in tools
    registry.register(ReadFileTool())
    registry.register(WriteFileTool())
    registry.register(ListFilesTool())
    registry.register(CalculatorTool())
    registry.register(WebSearchTool())
    registry.register(SendEmailTool())
    registry.register(CallApiTool())
    
    return registry


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Tool Registry")
    print("=" * 60)
    
    # Create a fresh registry
    print("\n1. Creating empty registry...")
    registry = ToolRegistry()
    print(f"   Registry: {registry}")
    
    # Create a simple test tool
    class TestTool(Tool):
        name = "test_tool"
        description = "A test tool"
        parameters = {"input": {"type": "string", "required": True}}
        
        def run(self, params):
            return ToolResult(success=True, output=f"Got: {params['input']}")
    
    # Register the tool
    print("\n2. Registering a tool...")
    registry.register(TestTool())
    print(f"   Registry now: {registry}")
    print(f"   Has 'test_tool': {registry.has('test_tool')}")
    
    # Get and use the tool
    print("\n3. Getting and using the tool...")
    tool = registry.get("test_tool")
    result = tool({"input": "Hello!"})
    print(f"   Result: {result}")
    
    # Execute via registry
    print("\n4. Executing via registry...")
    result = registry.execute("test_tool", {"input": "Via registry!"})
    print(f"   Result: {result}")
    
    # Try unknown tool
    result = registry.execute("unknown_tool", {})
    print(f"   Unknown tool result: {result}")
    
    # Test default registry with all built-in tools
    print("\n5. Testing default registry...")
    default = get_default_registry()
    print(f"   Default registry: {default}")
    print(f"   Available tools: {default.list_tools()}")
    
    # Get schemas for LLM context
    print("\n6. Getting tool schemas...")
    schemas = default.get_schemas()
    for schema in schemas[:3]:  # Show first 3
        print(f"   - {schema['name']}: {schema['description'][:50]}...")
    
    # Execute a real tool
    print("\n7. Executing real tools...")
    result = default.execute("calculate", {"expression": "2 + 2"})
    print(f"   calculate('2 + 2') = {result.output}")
    
    result = default.execute("search_web", {"query": "python"})
    print(f"   search_web('python') found {result.output['count']} results")
    
    print("\n" + "=" * 60)
    print("✓ Tool Registry working correctly!")
    print("=" * 60)
