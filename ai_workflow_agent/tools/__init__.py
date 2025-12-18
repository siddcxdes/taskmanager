# tools/__init__.py
"""
Tool system for the AI Workflow Agent.

Tools are the "hands" of the agent - they perform actual actions.
Each tool follows a standard interface for consistency.

Usage:
    from tools import get_default_registry
    
    registry = get_default_registry()
    result = registry.execute("calculate", {"expression": "2 + 2"})
"""

# Base classes - always safe to import
from tools.base import Tool, ToolResult

# Individual tools
from tools.file_tools import ReadFileTool, WriteFileTool, ListFilesTool
from tools.calculator import CalculatorTool
from tools.web_tools import WebSearchTool, SendEmailTool, CallApiTool

# Registry - import after tools to avoid circular imports
from tools.registry import ToolRegistry, get_default_registry, create_default_registry

__all__ = [
    # Base classes
    'Tool',
    'ToolResult',
    
    # Registry
    'ToolRegistry',
    'get_default_registry',
    'create_default_registry',
    
    # Built-in tools
    'ReadFileTool',
    'WriteFileTool',
    'ListFilesTool',
    'CalculatorTool',
    'WebSearchTool',
    'SendEmailTool',
    'CallApiTool',
]
