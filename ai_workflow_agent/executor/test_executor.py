# executor/test_executor.py
"""
Comprehensive test for the Executor.

Tests the complete flow from plan to execution to results.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from executor import Executor


def test_full_workflow():
    """
    Test a complete workflow:
    1. Read a file
    2. Do a calculation
    3. Search the web
    4. Write results to file
    """
    print("=" * 60)
    print("TEST: Full Workflow Execution")
    print("=" * 60)
    
    executor = Executor(verbose=True)
    
    plan = {
        "name": "full_workflow_test",
        "goal": "Test a complete multi-step workflow",
        "tasks": [
            {
                "id": 1,
                "action": "read_file",
                "description": "Read the config file",
                "parameters": {"path": "config.py"}
            },
            {
                "id": 2,
                "action": "calculate",
                "description": "Calculate a value",
                "parameters": {"expression": "2 ** 8"}
            },
            {
                "id": 3,
                "action": "search_web",
                "description": "Search for AI agents",
                "parameters": {"query": "ai agent"}
            },
            {
                "id": 4,
                "action": "write_file",
                "description": "Write the results",
                "parameters": {
                    "path": "data/test_result.txt",
                    "content": "Calculation result: {{2_output}}\nSearch completed."
                }
            }
        ]
    }
    
    result = executor.execute(plan)
    
    print(f"\n📊 Execution Report:")
    print(f"   Plan: {result.plan_name}")
    print(f"   Success: {result.success}")
    print(f"   Tasks: {result.successful_tasks}/{result.total_tasks}")
    
    # Verify the file was written
    if os.path.exists("data/test_result.txt"):
        with open("data/test_result.txt", "r") as f:
            content = f.read()
        print(f"\n📄 Written file content:")
        print(f"   {content}")
        os.remove("data/test_result.txt")  # Clean up
    
    return result.success


def test_error_recovery():
    """
    Test that stop_on_error=False continues after failure.
    """
    print("\n" + "=" * 60)
    print("TEST: Error Recovery (continue on error)")
    print("=" * 60)
    
    executor = Executor(verbose=True, stop_on_error=False)
    
    plan = {
        "name": "error_recovery_test",
        "goal": "Test continuing after errors",
        "tasks": [
            {
                "id": 1,
                "action": "calculate",
                "description": "This will work",
                "parameters": {"expression": "1 + 1"}
            },
            {
                "id": 2,
                "action": "read_file",
                "description": "This will fail",
                "parameters": {"path": "nonexistent.txt"}
            },
            {
                "id": 3,
                "action": "calculate",
                "description": "This should still run",
                "parameters": {"expression": "3 + 3"}
            }
        ]
    }
    
    result = executor.execute(plan)
    
    print(f"\n📊 Execution Report:")
    print(f"   Total tasks: {result.total_tasks}")
    print(f"   Successful: {result.successful_tasks}")
    print(f"   Failed: {result.failed_tasks}")
    
    # All 3 should have been attempted
    return result.total_tasks == 3 and result.successful_tasks == 2


def test_variable_chaining():
    """
    Test complex variable passing between tasks.
    """
    print("\n" + "=" * 60)
    print("TEST: Variable Chaining")
    print("=" * 60)
    
    executor = Executor(verbose=True)
    
    plan = {
        "name": "variable_chaining",
        "goal": "Chain calculations together",
        "tasks": [
            {
                "id": 1,
                "action": "calculate",
                "description": "Start with 5",
                "parameters": {"expression": "5"}
            },
            {
                "id": 2,
                "action": "calculate",
                "description": "Double it",
                "parameters": {"expression": "{{1_output}} * 2"}
            },
            {
                "id": 3,
                "action": "calculate",
                "description": "Add 10",
                "parameters": {"expression": "{{2_output}} + 10"}
            },
            {
                "id": 4,
                "action": "calculate",
                "description": "Square it",
                "parameters": {"expression": "{{3_output}} ** 2"}
            }
        ]
    }
    
    result = executor.execute(plan)
    
    # Should be: 5 -> 10 -> 20 -> 400
    expected = 400
    actual = result.get_task_output(4)
    
    print(f"\n📊 Chain result:")
    print(f"   5 -> ×2 -> +10 -> ^2 = {actual}")
    print(f"   Expected: {expected}")
    
    return actual == expected


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("AI WORKFLOW AGENT - EXECUTOR TESTS")
    print("=" * 60)
    
    results = []
    
    results.append(("Full Workflow", test_full_workflow()))
    results.append(("Error Recovery", test_error_recovery()))
    results.append(("Variable Chaining", test_variable_chaining()))
    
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
