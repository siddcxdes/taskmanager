"""
Robust Executor with Error Handling

This executor wraps the basic Executor with:
- Automatic retry logic
- Recovery strategies
- Error tracking
- Graceful degradation

WHY A SEPARATE FILE?
--------------------
We keep the basic Executor simple for learning.
This RobustExecutor adds error handling on top.
You can use whichever one fits your needs.
"""

import os
import sys
from datetime import datetime

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from executor.executor import TaskResult, ExecutionResult
from tools import get_default_registry, ToolRegistry
from validator import validate_plan
from errors.base import (
    AgentError, 
    ExecutionError, 
    ToolError, 
    ValidationError,
    RetryableError,
    FatalError,
    is_retryable
)
from errors.retry import retry_with_backoff, RetryConfig
from errors.handler import ErrorHandler, RecoveryStrategy


class RobustExecutor:
    """
    An executor with built-in error handling and recovery.
    
    Features:
    - Automatic retry for transient failures
    - Recovery strategies (retry, skip, abort, fallback)
    - Error tracking and reporting
    - Graceful degradation
    
    Usage:
        executor = RobustExecutor()
        result = executor.execute(plan)
        
        # Check error summary
        print(executor.get_error_summary())
    """
    
    def __init__(
        self,
        registry=None,
        retry_config=None,
        max_errors=10,
        max_consecutive_errors=3,
        fallbacks=None,
        verbose=True
    ):
        """
        Create a robust executor.
        
        Args:
            registry: ToolRegistry to use
            retry_config: Configuration for retry behavior
            max_errors: Stop after this many total errors
            max_consecutive_errors: Stop after this many errors in a row
            fallbacks: Dict of action -> fallback function
            verbose: Print progress during execution
        """
        self.registry = registry or get_default_registry()
        self.retry_config = retry_config or RetryConfig(
            max_retries=3,
            base_delay=1.0,
            max_delay=10.0
        )
        self.verbose = verbose
        
        # Create error handler
        self.error_handler = ErrorHandler(
            max_total_errors=max_errors,
            max_consecutive_errors=max_consecutive_errors,
            retry_config=self.retry_config,
            fallbacks=fallbacks or {}
        )
    
    def execute(self, plan):
        """
        Execute a plan with error handling.
        
        Args:
            plan: A validated plan dictionary
            
        Returns:
            ExecutionResult with results of all tasks
        """
        # Reset error handler for new execution
        self.error_handler.reset()
        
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
            print(f"EXECUTING PLAN (with error recovery): {plan_name}")
            print("=" * 60)
        
        # Get tasks
        tasks = plan.get("tasks", [])
        outputs = {}  # task_id -> output
        
        # Execute each task
        for task in tasks:
            task_id = task.get("id", "unknown")
            action = task.get("action", "unknown")
            
            if self.verbose:
                print(f"\n→ Executing {task_id}: {action}")
            
            # Try to execute with error recovery
            try:
                task_result = self._execute_task_with_recovery(task, outputs)
            except FatalError as e:
                # Unrecoverable error - abort
                if self.verbose:
                    print(f"  💀 Fatal error: {e.message}")
                    print(f"  ⚠ Aborting execution")
                
                task_result = TaskResult(
                    task_id=task_id,
                    action=action,
                    success=False,
                    error=f"Fatal: {e.message}"
                )
                result.add_task_result(task_result)
                result.finish(success=False)
                return result
            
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
        
        # Determine overall success
        all_success = all(r.success for r in result.task_results)
        result.finish(success=all_success)
        
        if self.verbose:
            self._print_summary(result)
        
        return result
    
    def _execute_task_with_recovery(self, task, outputs):
        """
        Execute a task with automatic error recovery.
        
        This wraps the basic execution with:
        1. Try to execute
        2. If error, determine recovery strategy
        3. Retry, skip, or use fallback as appropriate
        
        Returns:
            TaskResult
        """
        task_id = task.get("id", "unknown")
        action = task.get("action", "unknown")
        params = task.get("parameters", task.get("params", {}))
        
        # Resolve variable references
        resolved_params = self._resolve_params(params, outputs)
        
        # Check if tool exists
        if not self.registry.has(action):
            raise ValidationError(
                f"Unknown action: {action}",
                field="action",
                value=action
            )
        
        # Create a function that executes the tool
        def execute_tool():
            tool_result = self.registry.execute(action, resolved_params)
            if not tool_result.success:
                # Convert tool failure to exception for retry logic
                raise ToolError(
                    tool_result.error,
                    tool_name=action,
                    parameters=resolved_params
                )
            return tool_result
        
        # Try to execute with error handling
        try:
            tool_result = execute_tool()
            self.error_handler.mark_success()
            
            return TaskResult(
                task_id=task_id,
                action=action,
                success=True,
                output=tool_result.output
            )
            
        except Exception as e:
            # Let error handler decide what to do
            strategy = self.error_handler.handle(e, task_id, action)
            
            if strategy == RecoveryStrategy.RETRY:
                if self.verbose:
                    print(f"  ↻ Retrying (strategy: RETRY)")
                
                # Retry with backoff
                retry_result = retry_with_backoff(
                    execute_tool,
                    config=self.retry_config,
                    on_retry=lambda attempt, err, delay: (
                        print(f"    Attempt {attempt} failed, waiting {delay:.1f}s...")
                        if self.verbose else None
                    )
                )
                
                if retry_result.success:
                    self.error_handler.mark_success()
                    return TaskResult(
                        task_id=task_id,
                        action=action,
                        success=True,
                        output=retry_result.value.output
                    )
                else:
                    return TaskResult(
                        task_id=task_id,
                        action=action,
                        success=False,
                        error=f"Failed after {retry_result.attempts} attempts: {retry_result.final_error}"
                    )
            
            elif strategy == RecoveryStrategy.FALLBACK:
                if self.verbose:
                    print(f"  ↪ Using fallback (strategy: FALLBACK)")
                
                fallback = self.error_handler.fallbacks.get(action)
                if fallback:
                    try:
                        fallback_result = fallback(**resolved_params)
                        self.error_handler.mark_success()
                        return TaskResult(
                            task_id=task_id,
                            action=action,
                            success=True,
                            output=fallback_result
                        )
                    except Exception as fallback_error:
                        return TaskResult(
                            task_id=task_id,
                            action=action,
                            success=False,
                            error=f"Fallback failed: {fallback_error}"
                        )
            
            elif strategy == RecoveryStrategy.SKIP:
                if self.verbose:
                    print(f"  ⊘ Skipping (strategy: SKIP)")
                
                return TaskResult(
                    task_id=task_id,
                    action=action,
                    success=False,
                    error=f"Skipped: {e}"
                )
            
            else:  # ABORT
                if self.verbose:
                    print(f"  ✖ Aborting (strategy: ABORT)")
                raise FatalError(str(e), should_abort=True)
    
    def _resolve_params(self, params, outputs):
        """
        Resolve variable references in parameters.
        
        Replaces {{task_id_output}} with actual task outputs.
        """
        import re
        
        resolved = {}
        for key, value in params.items():
            if isinstance(value, str):
                # Find all {{task_id_output}} patterns
                def replace_var(match):
                    var_name = match.group(1)
                    # Parse: "task_1_output" -> task_id = "task_1"
                    if var_name.endswith("_output"):
                        task_id = var_name[:-7]  # Remove "_output"
                        if task_id in outputs:
                            return str(outputs[task_id])
                    return match.group(0)  # Keep original if not found
                
                resolved[key] = re.sub(r'\{\{(\w+)\}\}', replace_var, value)
            else:
                resolved[key] = value
        
        return resolved
    
    def _print_summary(self, result):
        """Print execution summary with error info."""
        print("\n" + "=" * 60)
        if result.success:
            print(f"✅ PLAN COMPLETED: {result.successful_tasks}/{result.total_tasks} tasks succeeded")
        else:
            print(f"❌ PLAN FAILED: {result.failed_tasks}/{result.total_tasks} tasks failed")
        
        # Show error summary if there were errors
        error_summary = self.error_handler.get_error_summary()
        if error_summary["total_errors"] > 0:
            print("\n📊 Error Summary:")
            print(f"   Total errors: {error_summary['total_errors']}")
            if error_summary["errors_by_type"]:
                print(f"   By type: {error_summary['errors_by_type']}")
        
        print("=" * 60)
    
    def get_error_summary(self):
        """Get summary of all errors during execution."""
        return self.error_handler.get_error_summary()


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("ROBUST EXECUTOR DEMONSTRATION")
    print("=" * 60)
    
    # Create a simple plan
    plan = {
        "name": "test_plan",
        "goal": "Test the robust executor with error handling",
        "tasks": [
            {
                "id": 1,
                "description": "Calculate 2 + 2",
                "action": "calculate",
                "parameters": {"expression": "2 + 2"}
            },
            {
                "id": 2,
                "description": "Calculate 10 * 5",
                "action": "calculate",
                "parameters": {"expression": "10 * 5"}
            }
        ]
    }
    
    # Create and run executor
    executor = RobustExecutor(verbose=True)
    result = executor.execute(plan)
    
    print("\n" + "-" * 60)
    print("Result details:")
    print(f"  Success: {result.success}")
    print(f"  Tasks: {result.successful_tasks}/{result.total_tasks}")
    
    for task_result in result.task_results:
        print(f"  - {task_result.task_id}: {task_result.output}")
