# executor/executor.py
"""
The Executor - runs plans step by step.

The Executor is the "engine" of the agent. It:
1. Takes a validated JSON plan
2. Executes each task in order
3. Uses the tool registry to perform actions
4. Passes outputs between tasks (using {{task_X_output}} syntax)
5. Tracks results and errors
6. Returns a complete execution report
"""

import os
import sys
import re
import time
from datetime import datetime

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools import get_default_registry, ToolRegistry
from validator import validate_plan


# ============================================================
# RESULT CLASSES
# ============================================================

class TaskResult:
    """
    Result of executing a single task.
    
    Tracks whether the task succeeded, its output, timing, etc.
    """
    
    def __init__(self, task_id, action, success, output=None, error=None):
        """
        Create a task result.
        
        Args:
            task_id: ID of the task (e.g., "task_1")
            action: The action that was executed
            success: Whether the task succeeded
            output: The output from the tool (if success)
            error: Error message (if failed)
        """
        self.task_id = task_id
        self.action = action
        self.success = success
        self.output = output
        self.error = error
        self.executed_at = datetime.now().isoformat()
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "task_id": self.task_id,
            "action": self.action,
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "executed_at": self.executed_at
        }
    
    def __repr__(self):
        status = "✓" if self.success else "✗"
        return f"TaskResult({status} {self.task_id}: {self.action})"


class ExecutionResult:
    """
    Result of executing an entire plan.
    
    Contains results for all tasks, overall success status, and timing.
    """
    
    def __init__(self, plan_name):
        """
        Create an execution result.
        
        Args:
            plan_name: Name of the plan being executed
        """
        self.plan_name = plan_name
        self.task_results = []  # List of TaskResult objects
        self.started_at = datetime.now().isoformat()
        self.finished_at = None
        self.success = False  # Set to True when all tasks complete
    
    def add_task_result(self, task_result):
        """Add a task result."""
        self.task_results.append(task_result)
    
    def finish(self, success):
        """Mark execution as finished."""
        self.finished_at = datetime.now().isoformat()
        self.success = success
    
    @property
    def total_tasks(self):
        """Total number of tasks executed."""
        return len(self.task_results)
    
    @property
    def successful_tasks(self):
        """Number of successful tasks."""
        return sum(1 for r in self.task_results if r.success)
    
    @property
    def failed_tasks(self):
        """Number of failed tasks."""
        return sum(1 for r in self.task_results if not r.success)
    
    def get_task_output(self, task_id):
        """Get the output of a specific task."""
        for result in self.task_results:
            if result.task_id == task_id:
                return result.output
        return None
    
    def to_dict(self):
        """Convert to dictionary."""
        return {
            "plan_name": self.plan_name,
            "success": self.success,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "total_tasks": self.total_tasks,
            "successful_tasks": self.successful_tasks,
            "failed_tasks": self.failed_tasks,
            "task_results": [r.to_dict() for r in self.task_results]
        }
    
    def __repr__(self):
        status = "✓" if self.success else "✗"
        return f"ExecutionResult({status} {self.plan_name}: {self.successful_tasks}/{self.total_tasks} tasks)"


# ============================================================
# THE EXECUTOR
# ============================================================

class Executor:
    """
    Executes validated plans using the tool registry.
    
    Usage:
        executor = Executor()
        result = executor.execute(plan)
        
        if result.success:
            print("All tasks completed!")
        else:
            print(f"Failed: {result.failed_tasks} tasks failed")
    """
    
    def __init__(self, registry=None, stop_on_error=True, verbose=True):
        """
        Create an executor.
        
        Args:
            registry: ToolRegistry to use (default: get_default_registry())
            stop_on_error: Stop execution if a task fails (default: True)
            verbose: Print progress during execution (default: True)
        """
        self.registry = registry or get_default_registry()
        self.stop_on_error = stop_on_error
        self.verbose = verbose
    
    def execute(self, plan):
        """
        Execute a plan.
        
        Args:
            plan: A validated plan dictionary
            
        Returns:
            ExecutionResult with results of all tasks
        """
        # Validate the plan first
        is_valid, errors = validate_plan(plan)
        if not is_valid:
            if self.verbose:
                print(f"❌ Invalid plan: {errors}")
            result = ExecutionResult(plan.get("name", "unknown"))
            result.finish(success=False)
            return result
        
        # Create execution result
        plan_name = plan.get("name", "unnamed_plan")
        result = ExecutionResult(plan_name)
        
        if self.verbose:
            print("=" * 60)
            print(f"EXECUTING PLAN: {plan_name}")
            print("=" * 60)
        
        # Get tasks in order
        tasks = plan.get("tasks", [])
        
        # Track outputs for variable substitution
        outputs = {}  # task_id -> output
        
        # Execute each task
        for task in tasks:
            task_id = task.get("id", "unknown")
            action = task.get("action", "unknown")
            
            if self.verbose:
                print(f"\n→ Executing {task_id}: {action}")
            
            # Execute the task
            task_result = self._execute_task(task, outputs)
            result.add_task_result(task_result)
            
            # Store output for later tasks
            if task_result.success:
                outputs[task_id] = task_result.output
                if self.verbose:
                    output_preview = str(task_result.output)[:100]
                    print(f"  ✓ Success: {output_preview}...")
            else:
                if self.verbose:
                    print(f"  ✗ Failed: {task_result.error}")
                
                # Stop if configured to stop on error
                if self.stop_on_error:
                    if self.verbose:
                        print(f"\n⚠ Stopping execution due to error")
                    result.finish(success=False)
                    return result
        
        # All tasks completed
        all_success = all(r.success for r in result.task_results)
        result.finish(success=all_success)
        
        if self.verbose:
            print("\n" + "=" * 60)
            if all_success:
                print(f"✅ PLAN COMPLETED: {result.successful_tasks}/{result.total_tasks} tasks succeeded")
            else:
                print(f"❌ PLAN FAILED: {result.failed_tasks}/{result.total_tasks} tasks failed")
            print("=" * 60)
        
        return result
    
    def _execute_task(self, task, outputs):
        """
        Execute a single task.
        
        Args:
            task: Task dictionary from the plan
            outputs: Dictionary of previous task outputs
            
        Returns:
            TaskResult
        """
        task_id = task.get("id", "unknown")
        action = task.get("action", "unknown")
        # Support both "params" and "parameters" field names
        params = task.get("parameters", task.get("params", {}))
        
        # Substitute variables in params
        resolved_params = self._resolve_params(params, outputs)
        
        # Check if tool exists
        if not self.registry.has(action):
            return TaskResult(
                task_id=task_id,
                action=action,
                success=False,
                error=f"Unknown action: {action}"
            )
        
        # Execute the tool
        try:
            tool_result = self.registry.execute(action, resolved_params)
            
            return TaskResult(
                task_id=task_id,
                action=action,
                success=tool_result.success,
                output=tool_result.output,
                error=tool_result.error
            )
            
        except Exception as e:
            return TaskResult(
                task_id=task_id,
                action=action,
                success=False,
                error=f"Execution error: {str(e)}"
            )
    
    def _resolve_params(self, params, outputs):
        """
        Resolve variable references in parameters.
        
        Replaces {{task_X_output}} with actual output from task_X.
        
        Args:
            params: Parameter dictionary with possible variable references
            outputs: Dictionary of previous task outputs
            
        Returns:
            New params dict with variables resolved
        """
        resolved = {}
        
        for key, value in params.items():
            if isinstance(value, str):
                # Look for {{task_X_output}} pattern
                resolved[key] = self._substitute_variables(value, outputs)
            elif isinstance(value, dict):
                # Recursively resolve nested dicts
                resolved[key] = self._resolve_params(value, outputs)
            elif isinstance(value, list):
                # Resolve each item in list
                resolved[key] = [
                    self._substitute_variables(v, outputs) if isinstance(v, str) else v
                    for v in value
                ]
            else:
                resolved[key] = value
        
        return resolved
    
    def _substitute_variables(self, text, outputs):
        """
        Substitute {{task_X_output}} or {{X_output}} variables in text.
        
        Supports:
        - {{task_1_output}} - reference to task 1's output
        - {{1_output}} - shorthand for task 1's output
        
        Args:
            text: String that may contain variable references
            outputs: Dictionary of task outputs (keyed by task_id)
            
        Returns:
            String with variables replaced
        """
        # Pattern 1: {{task_1_output}} format
        pattern1 = r'\{\{task_(\w+)_output\}\}'
        
        def replacer1(match):
            task_id = match.group(1)
            # Try both string and int keys
            if task_id in outputs:
                output = outputs[task_id]
            elif task_id.isdigit() and int(task_id) in outputs:
                output = outputs[int(task_id)]
            else:
                return match.group(0)
            return str(output) if not isinstance(output, str) else output
        
        text = re.sub(pattern1, replacer1, text)
        
        # Pattern 2: {{1_output}} shorthand format
        pattern2 = r'\{\{(\d+)_output\}\}'
        
        def replacer2(match):
            task_id_str = match.group(1)
            task_id_int = int(task_id_str)
            # Try both int and string keys
            if task_id_int in outputs:
                output = outputs[task_id_int]
            elif task_id_str in outputs:
                output = outputs[task_id_str]
            else:
                return match.group(0)
            return str(output) if not isinstance(output, str) else output
        
        text = re.sub(pattern2, replacer2, text)
        
        return text


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Executor")
    print("=" * 60)
    
    # Create executor
    executor = Executor(verbose=True)
    
    # Test Plan 1: Simple calculation
    print("\n" + "-" * 60)
    print("TEST 1: Simple Calculation Plan")
    print("-" * 60)
    
    simple_plan = {
        "name": "simple_math",
        "goal": "Calculate 2 + 2",
        "tasks": [
            {
                "id": 1,
                "action": "calculate",
                "description": "Add two numbers together",
                "parameters": {"expression": "2 + 2"}
            }
        ]
    }
    
    result = executor.execute(simple_plan)
    print(f"\nResult: {result}")
    
    # Test Plan 2: Multi-step with variable passing
    print("\n" + "-" * 60)
    print("TEST 2: Multi-step Plan")
    print("-" * 60)
    
    multi_step_plan = {
        "name": "file_and_calculate",
        "goal": "List files and do calculations",
        "tasks": [
            {
                "id": 1,
                "action": "list_files",
                "description": "List files in current directory",
                "parameters": {"path": "."}
            },
            {
                "id": 2,
                "action": "calculate",
                "description": "Do a calculation",
                "parameters": {"expression": "10 * 5 + 2"}
            },
            {
                "id": 3,
                "action": "search_web",
                "description": "Search for Python info",
                "parameters": {"query": "python"}
            }
        ]
    }
    
    result = executor.execute(multi_step_plan)
    print(f"\nResult: {result}")
    print(f"Task 2 output: {result.get_task_output(2)}")
    
    # Test Plan 3: Plan with error
    print("\n" + "-" * 60)
    print("TEST 3: Plan with Error (should stop)")
    print("-" * 60)
    
    error_plan = {
        "name": "error_plan",
        "goal": "This will fail on task 2",
        "tasks": [
            {
                "id": 1,
                "action": "calculate",
                "description": "First calculation",
                "parameters": {"expression": "5 + 5"}
            },
            {
                "id": 2,
                "action": "read_file",
                "description": "Try to read nonexistent file",
                "parameters": {"path": "nonexistent_file_xyz.txt"}
            },
            {
                "id": 3,
                "action": "calculate",
                "description": "This should not run",
                "parameters": {"expression": "100 + 100"}
            }
        ]
    }
    
    result = executor.execute(error_plan)
    print(f"\nResult: {result}")
    print(f"Tasks executed: {result.total_tasks}")
    
    # Test Plan 4: Variable substitution
    print("\n" + "-" * 60)
    print("TEST 4: Variable Substitution")
    print("-" * 60)
    
    var_plan = {
        "name": "variable_test",
        "goal": "Test variable passing between tasks",
        "tasks": [
            {
                "id": 1,
                "action": "calculate",
                "description": "Calculate 2 + 2",
                "parameters": {"expression": "2 + 2"}
            },
            {
                "id": 2,
                "action": "calculate",
                "description": "Multiply previous result by 10",
                "parameters": {"expression": "{{1_output}} * 10"}
            }
        ]
    }
    
    result = executor.execute(var_plan)
    print(f"\nResult: {result}")
    print(f"Task 1 output: {result.get_task_output(1)}")
    print(f"Task 2 output: {result.get_task_output(2)}")
    
    print("\n" + "=" * 60)
    print("✓ Executor tests complete!")
    print("=" * 60)
