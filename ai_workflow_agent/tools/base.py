# tools/base.py
"""
Base Tool class that all tools must inherit from.

This establishes a STANDARD INTERFACE so every tool:
1. Has a name (matches config.py ALLOWED_ACTIONS)
2. Has a description (for humans and LLMs)
3. Has defined parameters (what inputs it accepts)
4. Has a run() method (does the actual work)
5. Returns a consistent ToolResult format
"""


# ============================================================
# TOOL RESULT
# ============================================================
# Every tool returns this same structure - no surprises!

class ToolResult:
    """
    Standard result format from any tool.
    
    Why a class instead of a dict?
    - Type safety: we know exactly what fields exist
    - Consistency: every tool returns the same shape
    - Helpers: we can add useful methods
    """
    
    def __init__(self, success, output, error=None):
        """
        Create a tool result.
        
        Args:
            success: True if tool worked, False if it failed
            output: The result data (string, dict, list, etc.)
            error: Error message if success is False
        """
        self.success = success
        self.output = output
        self.error = error
    
    def to_dict(self):
        """Convert to dictionary (useful for JSON)."""
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error
        }
    
    def __repr__(self):
        """Nice string representation for debugging."""
        if self.success:
            return f"ToolResult(success=True, output={self.output!r})"
        else:
            return f"ToolResult(success=False, error={self.error!r})"


# ============================================================
# BASE TOOL CLASS
# ============================================================

class Tool:
    """
    Base class that all tools must inherit from.
    
    To create a new tool:
    1. Create a class that inherits from Tool
    2. Set the name, description, and parameters
    3. Implement the run() method
    
    Example:
        class MyTool(Tool):
            name = "my_tool"
            description = "Does something useful"
            parameters = {
                "input": {"type": "string", "required": True}
            }
            
            def run(self, params):
                result = do_something(params["input"])
                return ToolResult(success=True, output=result)
    """
    
    # These must be overridden by subclasses
    name = None          # Tool name (matches ALLOWED_ACTIONS)
    description = None   # What the tool does (for LLM context)
    parameters = {}      # Expected parameters and their types
    
    def __init__(self):
        """Validate that subclass set required attributes."""
        if self.name is None:
            raise ValueError(f"{self.__class__.__name__} must define 'name'")
        if self.description is None:
            raise ValueError(f"{self.__class__.__name__} must define 'description'")
    
    def validate_params(self, params):
        """
        Check that all required parameters are provided.
        
        Args:
            params: Dictionary of parameters passed to the tool
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if params is None:
            params = {}
            
        # Check each defined parameter
        for param_name, param_info in self.parameters.items():
            is_required = param_info.get("required", False)
            
            if is_required and param_name not in params:
                return False, f"Missing required parameter: {param_name}"
        
        return True, None
    
    def run(self, params):
        """
        Execute the tool with given parameters.
        
        This method MUST be overridden by subclasses.
        
        Args:
            params: Dictionary of parameters for the tool
            
        Returns:
            ToolResult with success status and output/error
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement run() method"
        )
    
    def __call__(self, params):
        """
        Allow calling tool like a function: tool(params)
        
        This wraps run() with parameter validation.
        """
        # Validate parameters first
        is_valid, error = self.validate_params(params)
        if not is_valid:
            return ToolResult(success=False, output=None, error=error)
        
        # Call the actual implementation
        try:
            return self.run(params)
        except Exception as e:
            # Catch any unexpected errors
            return ToolResult(
                success=False, 
                output=None, 
                error=f"Tool error: {str(e)}"
            )
    
    def get_schema(self):
        """
        Get tool schema for LLM context.
        
        Returns dict describing the tool for prompt building.
        """
        return {
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters
        }
    
    def __repr__(self):
        return f"Tool({self.name})"


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Base Tool Classes")
    print("=" * 60)
    
    # Test ToolResult
    print("\n1. Testing ToolResult...")
    
    success_result = ToolResult(success=True, output="Hello!")
    print(f"   Success result: {success_result}")
    print(f"   As dict: {success_result.to_dict()}")
    
    error_result = ToolResult(success=False, output=None, error="Something broke")
    print(f"   Error result: {error_result}")
    
    # Test that base Tool can't be used directly
    print("\n2. Testing Tool validation...")
    
    try:
        tool = Tool()
        print("   ERROR: Should have raised ValueError")
    except ValueError as e:
        print(f"   ✓ Correctly raised: {e}")
    
    # Test a simple custom tool
    print("\n3. Testing custom tool...")
    
    class EchoTool(Tool):
        name = "echo"
        description = "Echoes back the input"
        parameters = {
            "message": {"type": "string", "required": True}
        }
        
        def run(self, params):
            return ToolResult(success=True, output=params["message"])
    
    echo = EchoTool()
    print(f"   Created: {echo}")
    print(f"   Schema: {echo.get_schema()}")
    
    # Test calling the tool
    result = echo({"message": "Hello, World!"})
    print(f"   Result: {result}")
    
    # Test missing parameter
    result = echo({})
    print(f"   Missing param result: {result}")
    
    print("\n" + "=" * 60)
    print("✓ Base Tool classes working correctly!")
    print("=" * 60)
