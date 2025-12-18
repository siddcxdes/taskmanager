"""
Tests for Error Handling System

Run with: python errors/test_errors.py
"""

import os
import sys
import time

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from errors.base import (
    AgentError,
    ValidationError,
    ExecutionError,
    ToolError,
    PlanningError,
    RetryableError,
    FatalError,
    is_retryable,
    get_retry_delay
)
from errors.retry import retry_with_backoff, RetryConfig, simple_retry
from errors.handler import ErrorHandler, RecoveryStrategy


def test_error_classes():
    """Test that error classes work correctly."""
    print("Testing: Error Classes")
    
    # Test ValidationError
    error = ValidationError("Invalid field", field="name", value="123")
    assert error.message == "Invalid field"
    assert error.field == "name"
    assert error.value == "123"
    assert error.details["field"] == "name"
    
    # Test ExecutionError
    error = ExecutionError("Task failed", task_id="task_1", action="read_file")
    assert error.task_id == "task_1"
    assert error.action == "read_file"
    
    # Test ToolError
    error = ToolError("Tool failed", tool_name="calculator", parameters={"x": 1})
    assert error.tool_name == "calculator"
    
    # Test RetryableError
    error = RetryableError("Network timeout", retry_after=5, max_retries=3)
    assert error.retry_after == 5
    assert error.max_retries == 3
    
    # Test FatalError
    error = FatalError("Invalid API key", should_abort=True)
    assert error.should_abort == True
    
    # Test to_dict
    error_dict = error.to_dict()
    assert "error_type" in error_dict
    assert "message" in error_dict
    
    print("  ✓ All error classes work correctly")


def test_is_retryable():
    """Test the is_retryable helper function."""
    print("Testing: is_retryable Function")
    
    # RetryableError should always be retryable
    assert is_retryable(RetryableError("test")) == True
    
    # FatalError should never be retryable
    assert is_retryable(FatalError("test")) == False
    
    # ValidationError should not be retryable
    assert is_retryable(ValidationError("test")) == False
    
    # PlanningError should be retryable (LLM variability)
    assert is_retryable(PlanningError("test")) == True
    
    # ExecutionError with timeout should be retryable
    error = ExecutionError("Task failed", original_error=TimeoutError("timeout"))
    assert is_retryable(error) == True
    
    print("  ✓ is_retryable works correctly")


def test_retry_delay():
    """Test exponential backoff delay calculation."""
    print("Testing: Exponential Backoff Delays")
    
    # Test exponential backoff
    delay1 = get_retry_delay(Exception("test"), 1)
    delay2 = get_retry_delay(Exception("test"), 2)
    delay3 = get_retry_delay(Exception("test"), 3)
    
    assert delay1 == 1.0  # 1 * 2^0 = 1
    assert delay2 == 2.0  # 1 * 2^1 = 2
    assert delay3 == 4.0  # 1 * 2^2 = 4
    
    # Test that RetryableError's retry_after is respected
    error = RetryableError("test", retry_after=10)
    delay = get_retry_delay(error, 1)
    assert delay == 10
    
    print("  ✓ Exponential backoff works correctly")


def test_retry_config():
    """Test RetryConfig class."""
    print("Testing: RetryConfig")
    
    config = RetryConfig(
        max_retries=5,
        base_delay=2.0,
        max_delay=20.0,
        exponential_base=2.0
    )
    
    # Test delay calculation
    assert config.get_delay(1) == 2.0   # 2 * 2^0 = 2
    assert config.get_delay(2) == 4.0   # 2 * 2^1 = 4
    assert config.get_delay(3) == 8.0   # 2 * 2^2 = 8
    assert config.get_delay(4) == 16.0  # 2 * 2^3 = 16
    assert config.get_delay(5) == 20.0  # Capped at max_delay
    
    # Test should_retry
    assert config.should_retry(ConnectionError("test")) == True
    assert config.should_retry(RetryableError("test")) == True
    
    print("  ✓ RetryConfig works correctly")


def test_retry_with_backoff():
    """Test the retry_with_backoff function."""
    print("Testing: Retry with Backoff")
    
    # Test successful function
    def always_works():
        return "success"
    
    result = retry_with_backoff(always_works)
    assert result.success == True
    assert result.value == "success"
    assert result.attempts == 1
    
    # Test function that fails then succeeds
    call_count = 0
    def fails_twice():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise RetryableError(f"Fail {call_count}")
        return "finally!"
    
    config = RetryConfig(max_retries=5, base_delay=0.01)  # Fast for testing
    result = retry_with_backoff(fails_twice, config=config)
    
    assert result.success == True
    assert result.value == "finally!"
    assert result.attempts == 3
    
    # Test function that always fails
    def always_fails():
        raise RetryableError("nope")
    
    config = RetryConfig(max_retries=2, base_delay=0.01)
    result = retry_with_backoff(always_fails, config=config)
    
    assert result.success == False
    assert result.attempts == 3  # 1 initial + 2 retries
    assert len(result.errors) == 3
    
    print("  ✓ Retry with backoff works correctly")


def test_error_handler():
    """Test the ErrorHandler class."""
    print("Testing: Error Handler")
    
    handler = ErrorHandler(
        max_total_errors=5,
        max_consecutive_errors=3,
        retry_config=RetryConfig(max_retries=2)
    )
    
    # Test ValidationError -> SKIP
    strategy = handler.handle(ValidationError("bad input"), task_id="t1")
    assert strategy == RecoveryStrategy.SKIP
    
    # Test FatalError with should_abort -> ABORT
    handler.reset()
    strategy = handler.handle(FatalError("fatal", should_abort=True), task_id="t2")
    assert strategy == RecoveryStrategy.ABORT
    
    # Test RetryableError -> RETRY
    handler.reset()
    strategy = handler.handle(RetryableError("timeout"), task_id="t3")
    assert strategy == RecoveryStrategy.RETRY
    
    # Test consecutive error limit
    handler.reset()
    for i in range(3):
        strategy = handler.handle(ExecutionError(f"error {i}"), task_id=f"t{i}")
    assert strategy == RecoveryStrategy.ABORT  # Hit consecutive limit
    
    print("  ✓ Error handler works correctly")


def test_error_handler_fallback():
    """Test error handler with fallback functions."""
    print("Testing: Error Handler Fallbacks")
    
    # Define a fallback function
    def fallback_read(path=None):
        return f"Fallback content for {path}"
    
    handler = ErrorHandler(
        fallbacks={"read_file": fallback_read}
    )
    
    # Verify fallback is registered
    assert "read_file" in handler.fallbacks
    assert handler.fallbacks["read_file"]("test.txt") == "Fallback content for test.txt"
    
    # Verify error handler can be created with fallbacks
    assert handler.max_total_errors == 10  # Default value
    
    print("  ✓ Error handler fallbacks work correctly")


def test_error_summary():
    """Test error summary generation."""
    print("Testing: Error Summary")
    
    handler = ErrorHandler()
    
    # Generate some errors
    handler.handle(ValidationError("error 1"), task_id="t1")
    handler.handle(ExecutionError("error 2"), task_id="t2")
    handler.handle(ValidationError("error 3"), task_id="t1")
    handler.mark_success()  # Reset consecutive count
    
    summary = handler.get_error_summary()
    
    assert summary["total_errors"] == 3
    assert summary["errors_by_type"]["ValidationError"] == 2
    assert summary["errors_by_type"]["ExecutionError"] == 1
    assert summary["errors_by_task"]["t1"] == 2
    assert summary["errors_by_task"]["t2"] == 1
    
    print("  ✓ Error summary works correctly")


def test_simple_retry():
    """Test the simple_retry helper function."""
    print("Testing: Simple Retry")
    
    # Test with function that eventually works
    counter = 0
    def works_on_third():
        nonlocal counter
        counter += 1
        if counter < 3:
            raise ValueError("not yet")
        return "done"
    
    result = simple_retry(works_on_third, max_attempts=5, delay=0.01)
    assert result == "done"
    assert counter == 3
    
    # Test with function that always fails
    def always_fails():
        raise ValueError("nope")
    
    try:
        simple_retry(always_fails, max_attempts=2, delay=0.01)
        assert False, "Should have raised"
    except ValueError as e:
        assert str(e) == "nope"
    
    print("  ✓ Simple retry works correctly")


# =============================================================================
# RUN ALL TESTS
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("ERROR HANDLING TESTS")
    print("=" * 60)
    print()
    
    tests = [
        test_error_classes,
        test_is_retryable,
        test_retry_delay,
        test_retry_config,
        test_retry_with_backoff,
        test_error_handler,
        test_error_handler_fallback,
        test_error_summary,
        test_simple_retry,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"  ✗ FAILED: {e}")
            failed += 1
    
    print()
    print("=" * 60)
    if failed == 0:
        print(f"✅ All {passed} tests passed!")
    else:
        print(f"❌ {failed} tests failed, {passed} passed")
    print("=" * 60)
