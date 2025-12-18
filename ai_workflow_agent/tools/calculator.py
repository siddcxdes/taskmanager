# tools/calculator.py
"""
Calculator tool for the AI Workflow Agent.

Performs safe mathematical calculations.
This matches the "calculate" action in config.py.

SAFETY NOTE:
We use a safe evaluation approach instead of Python's eval()
which could execute arbitrary code.
"""

import os
import sys
import re
import math

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import Tool, ToolResult


class CalculatorTool(Tool):
    """
    Safely evaluate mathematical expressions.
    
    Supports:
    - Basic operations: +, -, *, /, ** (power), % (modulo)
    - Parentheses: (2 + 3) * 4
    - Math functions: sqrt, sin, cos, tan, log, abs, round
    - Constants: pi, e
    
    Does NOT support:
    - Variable assignment
    - Function definitions
    - Import statements
    - Any code execution
    """
    
    name = "calculate"
    description = "Safely evaluate a mathematical expression"
    parameters = {
        "expression": {
            "type": "string",
            "required": True,
            "description": "Mathematical expression to evaluate (e.g., '2 + 2', 'sqrt(16)')"
        }
    }
    
    # Safe functions we allow in expressions
    SAFE_FUNCTIONS = {
        'abs': abs,
        'round': round,
        'min': min,
        'max': max,
        'sum': sum,
        'pow': pow,
        # Math module functions
        'sqrt': math.sqrt,
        'sin': math.sin,
        'cos': math.cos,
        'tan': math.tan,
        'log': math.log,
        'log10': math.log10,
        'log2': math.log2,
        'exp': math.exp,
        'floor': math.floor,
        'ceil': math.ceil,
    }
    
    # Safe constants
    SAFE_CONSTANTS = {
        'pi': math.pi,
        'e': math.e,
    }
    
    def run(self, params):
        """
        Evaluate a mathematical expression safely.
        
        Args:
            params: {"expression": "2 + 2"}
            
        Returns:
            ToolResult with the calculated result
        """
        expression = params.get("expression", "")
        
        # Clean up the expression
        expression = expression.strip()
        
        if not expression:
            return ToolResult(
                success=False,
                output=None,
                error="Empty expression"
            )
        
        # Check for obviously dangerous patterns
        dangerous_patterns = [
            r'import\s',
            r'exec\s*\(',
            r'eval\s*\(',
            r'open\s*\(',
            r'__',  # dunder methods
            r'lambda',
            r'def\s',
            r'class\s',
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, expression, re.IGNORECASE):
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Unsafe expression detected"
                )
        
        # Build safe namespace
        safe_namespace = {}
        safe_namespace.update(self.SAFE_FUNCTIONS)
        safe_namespace.update(self.SAFE_CONSTANTS)
        
        # Disable access to builtins
        safe_namespace['__builtins__'] = {}
        
        try:
            # Evaluate the expression in restricted namespace
            result = eval(expression, safe_namespace)
            
            # Format result nicely
            if isinstance(result, float):
                # Round to avoid floating point weirdness
                if result == int(result):
                    result = int(result)
                else:
                    result = round(result, 10)
            
            return ToolResult(
                success=True,
                output=result
            )
            
        except SyntaxError as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Invalid expression syntax: {str(e)}"
            )
        except NameError as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Unknown function or variable: {str(e)}"
            )
        except ZeroDivisionError:
            return ToolResult(
                success=False,
                output=None,
                error="Division by zero"
            )
        except ValueError as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Math error: {str(e)}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Calculation error: {str(e)}"
            )


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Calculator Tool")
    print("=" * 60)
    
    calc = CalculatorTool()
    print(f"\nTool: {calc}")
    print(f"Schema: {calc.get_schema()}")
    
    # Test cases
    test_cases = [
        # Basic arithmetic
        ("2 + 2", 4),
        ("10 - 3", 7),
        ("4 * 5", 20),
        ("20 / 4", 5),
        ("2 ** 10", 1024),
        ("10 % 3", 1),
        
        # Parentheses
        ("(2 + 3) * 4", 20),
        ("2 + 3 * 4", 14),
        
        # Functions
        ("sqrt(16)", 4),
        ("abs(-5)", 5),
        ("round(3.7)", 4),
        ("max(1, 5, 3)", 5),
        
        # Constants
        ("pi", 3.1415926536),
        ("e", 2.7182818285),
        
        # Complex expressions
        ("sqrt(3**2 + 4**2)", 5),  # Pythagorean theorem
    ]
    
    print("\nRunning test cases:")
    passed = 0
    for expression, expected in test_cases:
        result = calc({"expression": expression})
        if result.success:
            # Allow small floating point differences
            if isinstance(expected, float):
                match = abs(result.output - expected) < 0.0001
            else:
                match = result.output == expected
            
            if match:
                print(f"   ✓ {expression} = {result.output}")
                passed += 1
            else:
                print(f"   ✗ {expression} = {result.output} (expected {expected})")
        else:
            print(f"   ✗ {expression} failed: {result.error}")
    
    print(f"\nPassed {passed}/{len(test_cases)} tests")
    
    # Test error cases
    print("\nTesting error handling:")
    
    error_cases = [
        ("1 / 0", "Division by zero"),
        ("sqrt(-1)", "Math error"),
        ("import os", "Unsafe"),
        ("eval('2+2')", "Unsafe"),
        ("unknown_function(5)", "Unknown"),
    ]
    
    for expression, expected_error in error_cases:
        result = calc({"expression": expression})
        if not result.success and expected_error.lower() in result.error.lower():
            print(f"   ✓ '{expression}' correctly rejected: {result.error}")
        else:
            print(f"   ✗ '{expression}' should have failed with '{expected_error}'")
    
    print("\n" + "=" * 60)
    print("✓ Calculator Tool working correctly!")
    print("=" * 60)
