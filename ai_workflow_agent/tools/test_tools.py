# tools/test_tools.py
"""
Test file to validate all tools work correctly and match config.py.

This ensures:
1. All ALLOWED_ACTIONS have corresponding tools (or are marked as TODO)
2. All tools in registry are in ALLOWED_ACTIONS
3. Tools can be executed through the registry
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import ALLOWED_ACTIONS, ACTION_DESCRIPTIONS
from tools import get_default_registry


def test_tool_config_sync():
    """Test that tools and config.py are in sync."""
    print("=" * 60)
    print("TEST: Tool-Config Synchronization")
    print("=" * 60)
    
    registry = get_default_registry()
    registered_tools = set(registry.list_tools())
    allowed_actions = set(ALLOWED_ACTIONS)
    
    print(f"\nRegistered tools: {sorted(registered_tools)}")
    print(f"Allowed actions:  {sorted(allowed_actions)}")
    
    # Check for tools in registry but not in ALLOWED_ACTIONS
    extra_tools = registered_tools - allowed_actions
    if extra_tools:
        print(f"\n⚠ WARNING: Tools in registry but NOT in ALLOWED_ACTIONS:")
        for tool in extra_tools:
            print(f"   - {tool}")
    
    # Check for allowed actions without tools (TODO items)
    missing_tools = allowed_actions - registered_tools
    if missing_tools:
        print(f"\n📝 TODO: Actions in config.py without tools yet:")
        for action in missing_tools:
            desc = ACTION_DESCRIPTIONS.get(action, "No description")
            print(f"   - {action}: {desc}")
    
    # Check for matching items
    matching = registered_tools & allowed_actions
    print(f"\n✅ Matching tools and actions: {len(matching)}")
    for name in sorted(matching):
        print(f"   - {name}")
    
    return len(extra_tools) == 0  # Pass if no unauthorized tools


def test_tool_execution():
    """Test that all registered tools can be executed."""
    print("\n" + "=" * 60)
    print("TEST: Tool Execution")
    print("=" * 60)
    
    registry = get_default_registry()
    
    # Test cases for each tool
    test_cases = {
        "read_file": {"path": "config.py"},
        "write_file": {"path": "data/test_output.txt", "content": "Test content"},
        "list_files": {"path": "."},
        "calculate": {"expression": "2 * 3 + 4"},
        "search_web": {"query": "python programming"},
        "send_email": {"to": "test@example.com", "subject": "Test", "body": "Test body"},
        "call_api": {"url": "https://api.example.com/test"},
    }
    
    passed = 0
    failed = 0
    
    for tool_name, params in test_cases.items():
        result = registry.execute(tool_name, params)
        
        if result.success:
            print(f"   ✓ {tool_name}: {str(result.output)[:50]}...")
            passed += 1
        else:
            print(f"   ✗ {tool_name}: {result.error}")
            failed += 1
    
    # Clean up test file
    test_file = "data/test_output.txt"
    if os.path.exists(test_file):
        os.remove(test_file)
    
    print(f"\nResults: {passed} passed, {failed} failed")
    return failed == 0


def test_tool_schemas():
    """Test that all tools have proper schemas."""
    print("\n" + "=" * 60)
    print("TEST: Tool Schemas")
    print("=" * 60)
    
    registry = get_default_registry()
    schemas = registry.get_schemas()
    
    all_valid = True
    
    for schema in schemas:
        name = schema.get("name")
        description = schema.get("description")
        parameters = schema.get("parameters", {})
        
        issues = []
        
        if not name:
            issues.append("missing name")
        if not description:
            issues.append("missing description")
        if not parameters:
            issues.append("no parameters defined")
        
        if issues:
            print(f"   ⚠ {name or 'UNKNOWN'}: {', '.join(issues)}")
            all_valid = False
        else:
            # Check for required parameters
            required_count = sum(1 for p in parameters.values() 
                                if isinstance(p, dict) and p.get("required"))
            print(f"   ✓ {name}: {len(parameters)} params ({required_count} required)")
    
    return all_valid


def test_tool_error_handling():
    """Test that tools handle errors gracefully."""
    print("\n" + "=" * 60)
    print("TEST: Error Handling")
    print("=" * 60)
    
    registry = get_default_registry()
    
    error_cases = [
        ("read_file", {"path": "nonexistent_file_xyz.txt"}, "not found"),
        ("calculate", {"expression": "1/0"}, "zero"),
        ("calculate", {"expression": "import os"}, "unsafe"),
        ("send_email", {"to": "not-an-email", "subject": "x", "body": "x"}, "invalid"),
        ("call_api", {"url": "not-a-url"}, "invalid"),
    ]
    
    passed = 0
    
    for tool_name, params, expected_error in error_cases:
        result = registry.execute(tool_name, params)
        
        if not result.success and expected_error.lower() in result.error.lower():
            print(f"   ✓ {tool_name} correctly handled: {result.error[:50]}...")
            passed += 1
        else:
            print(f"   ✗ {tool_name} should have failed with '{expected_error}'")
    
    print(f"\nPassed {passed}/{len(error_cases)} error handling tests")
    return passed == len(error_cases)


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("AI WORKFLOW AGENT - TOOL TESTS")
    print("=" * 60)
    
    results = []
    
    results.append(("Config Sync", test_tool_config_sync()))
    results.append(("Execution", test_tool_execution()))
    results.append(("Schemas", test_tool_schemas()))
    results.append(("Error Handling", test_tool_error_handling()))
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + ("✅ All tests passed!" if all_passed else "❌ Some tests failed"))
    print("=" * 60)


if __name__ == "__main__":
    main()
