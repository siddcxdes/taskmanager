"""
Error Handler with Recovery Strategies

WHAT IS AN ERROR HANDLER?
-------------------------
When an error occurs, we need to decide:
1. Should we retry?
2. Should we skip this task and continue?
3. Should we abort everything?
4. Should we try a fallback approach?

The ErrorHandler makes these decisions based on:
- The type of error
- The recovery strategy configured
- How many retries we've already done

RECOVERY STRATEGIES:
-------------------
1. RETRY    - Try the same operation again
2. SKIP     - Skip this task, continue with others  
3. ABORT    - Stop everything, report failure
4. FALLBACK - Try an alternative approach

VISUALIZED:
-----------
    Error Occurs
         │
         ▼
    ┌─────────────┐
    │ Is it       │──YES──→ RETRY with backoff
    │ retryable?  │
    └─────────────┘
         │ NO
         ▼
    ┌─────────────┐
    │ Is it       │──YES──→ ABORT (stop everything)
    │ fatal?      │
    └─────────────┘
         │ NO
         ▼
    ┌─────────────┐
    │ Has         │──YES──→ Use FALLBACK
    │ fallback?   │
    └─────────────┘
         │ NO
         ▼
       SKIP task
"""

from enum import Enum
from typing import Callable, Any, Dict, Optional, List
from dataclasses import dataclass, field
from datetime import datetime

from errors.base import (
    AgentError, 
    ValidationError, 
    ExecutionError, 
    ToolError,
    PlanningError,
    RetryableError, 
    FatalError,
    is_retryable
)
from errors.retry import retry_with_backoff, RetryConfig


class RecoveryStrategy(Enum):
    """
    Possible ways to recover from an error.
    
    RETRY: Try the operation again (with backoff)
    SKIP: Skip this task, continue with the rest
    ABORT: Stop the entire workflow
    FALLBACK: Use an alternative approach
    """
    RETRY = "retry"
    SKIP = "skip"
    ABORT = "abort"
    FALLBACK = "fallback"


@dataclass
class ErrorRecord:
    """
    Record of an error that occurred.
    
    We keep track of all errors for:
    - Debugging
    - Reporting to the user
    - Deciding if we should stop retrying
    """
    error: Exception
    task_id: Optional[str]
    timestamp: datetime = field(default_factory=datetime.now)
    strategy_used: Optional[RecoveryStrategy] = None
    recovered: bool = False
    
    def to_dict(self) -> dict:
        """Convert to dictionary for logging."""
        return {
            "error_type": type(self.error).__name__,
            "message": str(self.error),
            "task_id": self.task_id,
            "timestamp": self.timestamp.isoformat(),
            "strategy": self.strategy_used.value if self.strategy_used else None,
            "recovered": self.recovered
        }


class ErrorHandler:
    """
    Handles errors and decides on recovery strategies.
    
    Usage:
        handler = ErrorHandler()
        
        try:
            risky_operation()
        except Exception as e:
            strategy = handler.handle(e, task_id="task_1")
            if strategy == RecoveryStrategy.RETRY:
                # Retry the operation
            elif strategy == RecoveryStrategy.SKIP:
                # Skip and continue
            elif strategy == RecoveryStrategy.ABORT:
                # Stop everything
    """
    
    def __init__(
        self,
        max_total_errors: int = 10,
        max_consecutive_errors: int = 3,
        retry_config: RetryConfig = None,
        fallbacks: Dict[str, Callable] = None
    ):
        """
        Args:
            max_total_errors: Stop after this many total errors
            max_consecutive_errors: Stop after this many errors in a row
            retry_config: Configuration for retry behavior
            fallbacks: Dict of action -> fallback function
        """
        self.max_total_errors = max_total_errors
        self.max_consecutive_errors = max_consecutive_errors
        self.retry_config = retry_config or RetryConfig()
        self.fallbacks = fallbacks or {}
        
        # Track errors
        self.error_history: List[ErrorRecord] = []
        self.consecutive_errors = 0
        self.retry_counts: Dict[str, int] = {}  # task_id -> retry count
    
    def handle(
        self, 
        error: Exception, 
        task_id: str = None,
        action: str = None
    ) -> RecoveryStrategy:
        """
        Decide how to handle an error.
        
        Args:
            error: The exception that occurred
            task_id: ID of the task that failed (optional)
            action: The action that was being performed
            
        Returns:
            RecoveryStrategy indicating what to do
        """
        # Record the error
        record = ErrorRecord(error=error, task_id=task_id)
        self.error_history.append(record)
        self.consecutive_errors += 1
        
        # Check if we've hit error limits
        if len(self.error_history) >= self.max_total_errors:
            record.strategy_used = RecoveryStrategy.ABORT
            return RecoveryStrategy.ABORT
        
        if self.consecutive_errors >= self.max_consecutive_errors:
            record.strategy_used = RecoveryStrategy.ABORT
            return RecoveryStrategy.ABORT
        
        # Determine strategy based on error type
        strategy = self._determine_strategy(error, task_id, action)
        record.strategy_used = strategy
        
        return strategy
    
    def _determine_strategy(
        self, 
        error: Exception, 
        task_id: str,
        action: str
    ) -> RecoveryStrategy:
        """
        Determine the recovery strategy for an error.
        
        This is the core logic:
        1. Fatal errors → ABORT
        2. Retryable errors (if retries left) → RETRY
        3. Has fallback for this action → FALLBACK
        4. Otherwise → SKIP
        """
        # Fatal errors always abort
        if isinstance(error, FatalError):
            if error.should_abort:
                return RecoveryStrategy.ABORT
            else:
                return RecoveryStrategy.SKIP
        
        # Validation errors can't be fixed by retrying
        if isinstance(error, ValidationError):
            return RecoveryStrategy.SKIP
        
        # Check if we should retry
        if is_retryable(error):
            # Check retry count for this task
            retry_count = self.retry_counts.get(task_id, 0)
            if retry_count < self.retry_config.max_retries:
                self.retry_counts[task_id] = retry_count + 1
                return RecoveryStrategy.RETRY
        
        # Check if we have a fallback for this action
        if action and action in self.fallbacks:
            return RecoveryStrategy.FALLBACK
        
        # Default: skip this task and continue
        return RecoveryStrategy.SKIP
    
    def execute_with_recovery(
        self,
        func: Callable,
        task_id: str = None,
        action: str = None,
        **kwargs
    ) -> tuple:
        """
        Execute a function with automatic error recovery.
        
        Args:
            func: The function to execute
            task_id: ID of the task
            action: The action being performed
            **kwargs: Arguments to pass to the function
            
        Returns:
            Tuple of (success: bool, result: Any, error: Exception or None)
        """
        try:
            result = func(**kwargs)
            self.mark_success()  # Reset consecutive error count
            return (True, result, None)
            
        except Exception as e:
            strategy = self.handle(e, task_id, action)
            
            if strategy == RecoveryStrategy.RETRY:
                # Use retry_with_backoff
                retry_result = retry_with_backoff(
                    func,
                    kwargs=kwargs,
                    config=self.retry_config,
                    on_retry=lambda attempt, err, delay: print(
                        f"  Retry {attempt} for {task_id}: waiting {delay:.1f}s"
                    )
                )
                
                if retry_result.success:
                    self.mark_success()
                    return (True, retry_result.value, None)
                else:
                    return (False, None, retry_result.final_error)
            
            elif strategy == RecoveryStrategy.FALLBACK:
                # Try the fallback function
                fallback_func = self.fallbacks.get(action)
                if fallback_func:
                    try:
                        result = fallback_func(**kwargs)
                        self.mark_success()
                        return (True, result, None)
                    except Exception as fallback_error:
                        return (False, None, fallback_error)
            
            elif strategy == RecoveryStrategy.SKIP:
                # Return failure but don't abort
                return (False, None, e)
            
            else:  # ABORT
                # Re-raise to stop execution
                raise
    
    def mark_success(self):
        """Mark a successful operation (resets consecutive error count)."""
        self.consecutive_errors = 0
    
    def get_error_summary(self) -> dict:
        """Get a summary of all errors that occurred."""
        return {
            "total_errors": len(self.error_history),
            "consecutive_errors": self.consecutive_errors,
            "errors_by_type": self._count_by_type(),
            "errors_by_task": self._count_by_task(),
            "recent_errors": [e.to_dict() for e in self.error_history[-5:]]
        }
    
    def _count_by_type(self) -> dict:
        """Count errors by type."""
        counts = {}
        for record in self.error_history:
            error_type = type(record.error).__name__
            counts[error_type] = counts.get(error_type, 0) + 1
        return counts
    
    def _count_by_task(self) -> dict:
        """Count errors by task ID."""
        counts = {}
        for record in self.error_history:
            if record.task_id:
                counts[record.task_id] = counts.get(record.task_id, 0) + 1
        return counts
    
    def reset(self):
        """Reset all error tracking."""
        self.error_history = []
        self.consecutive_errors = 0
        self.retry_counts = {}


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("ERROR HANDLER DEMONSTRATION")
    print("=" * 60)
    
    # Create handler
    handler = ErrorHandler(
        max_total_errors=10,
        max_consecutive_errors=3,
        retry_config=RetryConfig(max_retries=2, base_delay=0.1)
    )
    
    # Example 1: Handle different error types
    print("\n1. Handling different error types:")
    print("-" * 40)
    
    errors_to_test = [
        ValidationError("Invalid input", field="name"),
        RetryableError("Network timeout"),
        FatalError("Invalid API key", should_abort=True),
        ExecutionError("Task failed", task_id="1"),
    ]
    
    for error in errors_to_test:
        handler.reset()  # Reset between tests
        strategy = handler.handle(error, task_id="test_task")
        print(f"  {type(error).__name__:20} → {strategy.value}")
    
    # Example 2: Execute with recovery
    print("\n2. Execute with automatic recovery:")
    print("-" * 40)
    
    handler.reset()
    call_count = 0
    
    def flaky_operation():
        global call_count
        call_count += 1
        if call_count < 3:
            raise RetryableError(f"Failed on attempt {call_count}")
        return f"Success on attempt {call_count}!"
    
    success, result, error = handler.execute_with_recovery(
        flaky_operation,
        task_id="flaky_task"
    )
    
    if success:
        print(f"  ✓ {result}")
    else:
        print(f"  ✗ Failed: {error}")
    
    # Example 3: Consecutive error limit
    print("\n3. Consecutive error limit:")
    print("-" * 40)
    
    handler.reset()
    
    def always_fails():
        raise ExecutionError("This always fails")
    
    for i in range(5):
        try:
            strategy = handler.handle(
                ExecutionError(f"Error {i+1}"),
                task_id=f"task_{i}"
            )
            print(f"  Error {i+1}: strategy = {strategy.value}")
            if strategy == RecoveryStrategy.ABORT:
                print("  → Stopping due to too many errors")
                break
        except Exception as e:
            print(f"  Aborted: {e}")
            break
    
    # Example 4: Error summary
    print("\n4. Error summary:")
    print("-" * 40)
    summary = handler.get_error_summary()
    print(f"  Total errors: {summary['total_errors']}")
    print(f"  Consecutive: {summary['consecutive_errors']}")
    print(f"  By type: {summary['errors_by_type']}")
    
    print("\n" + "=" * 60)
    print("All examples completed!")
