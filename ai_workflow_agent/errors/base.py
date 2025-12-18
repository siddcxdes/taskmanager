"""
Base Error Classes
Custom exceptions for different types of failures in the agent.

WHY CUSTOM ERRORS?
------------------
Python has built-in exceptions like ValueError, but they don't tell us:
- Is this error retryable?
- What component failed?
- What should we do about it?

Custom errors give us more control over how to handle failures.
"""


class AgentError(Exception):
    """
    Base class for all agent errors.
    
    All our custom errors inherit from this, so you can:
    - Catch all agent errors with: except AgentError
    - Or catch specific ones with: except ValidationError
    
    Think of it like a family tree:
    
        AgentError (parent)
            ├── ValidationError
            ├── PlanningError
            ├── ExecutionError
            ├── ToolError
            ├── RetryableError
            └── FatalError
    """
    
    def __init__(self, message, details=None):
        """
        Args:
            message: What went wrong (human readable)
            details: Extra info for debugging (dict)
        """
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def to_dict(self):
        """Convert error to dictionary (useful for logging/API responses)."""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details
        }


class ValidationError(AgentError):
    """
    Raised when validation fails.
    
    Examples:
    - Invalid JSON schema
    - Unknown action type
    - Missing required field
    
    NOT RETRYABLE - the input is wrong, retrying won't help.
    """
    
    def __init__(self, message, field=None, value=None):
        details = {}
        if field:
            details["field"] = field
        if value is not None:
            details["value"] = value
        super().__init__(message, details)
        self.field = field
        self.value = value


class PlanningError(AgentError):
    """
    Raised when the planner fails to create a valid plan.
    
    Examples:
    - LLM returns invalid JSON
    - LLM doesn't understand the request
    - API call to LLM fails
    
    MAY BE RETRYABLE - LLM responses can vary, trying again might work.
    """
    
    def __init__(self, message, prompt=None, response=None):
        details = {}
        if prompt:
            details["prompt"] = prompt[:200]  # Truncate for logging
        if response:
            details["response"] = response[:200]
        super().__init__(message, details)
        self.prompt = prompt
        self.response = response


class ExecutionError(AgentError):
    """
    Raised when task execution fails.
    
    Examples:
    - Tool returns an error
    - Task times out
    - Dependency task failed
    
    MAY BE RETRYABLE - depends on the specific error.
    """
    
    def __init__(self, message, task_id=None, action=None, original_error=None):
        details = {
            "task_id": task_id,
            "action": action
        }
        if original_error:
            details["original_error"] = str(original_error)
        super().__init__(message, details)
        self.task_id = task_id
        self.action = action
        self.original_error = original_error


class ToolError(AgentError):
    """
    Raised when a tool fails to execute.
    
    Examples:
    - File not found
    - Network timeout
    - Invalid parameters
    
    MAY BE RETRYABLE - network issues often are, file not found isn't.
    """
    
    def __init__(self, message, tool_name=None, parameters=None, original_error=None):
        details = {
            "tool_name": tool_name,
            "parameters": parameters
        }
        if original_error:
            details["original_error"] = str(original_error)
        super().__init__(message, details)
        self.tool_name = tool_name
        self.parameters = parameters
        self.original_error = original_error


class RetryableError(AgentError):
    """
    Marks an error as retryable.
    
    Use this when you KNOW the error is temporary:
    - Network timeout (might work next time)
    - Rate limit (wait and try again)
    - Temporary server error (503, 504)
    
    The retry system will automatically retry these.
    """
    
    def __init__(self, message, retry_after=None, max_retries=3):
        """
        Args:
            message: What went wrong
            retry_after: Suggested seconds to wait before retry
            max_retries: How many times to retry
        """
        details = {
            "retry_after": retry_after,
            "max_retries": max_retries
        }
        super().__init__(message, details)
        self.retry_after = retry_after
        self.max_retries = max_retries


class FatalError(AgentError):
    """
    Marks an error as NOT retryable.
    
    Use this when retrying is pointless:
    - Authentication failed (wrong API key)
    - Permission denied (won't change)
    - Resource doesn't exist (won't appear)
    
    The system should stop and report this error.
    """
    
    def __init__(self, message, should_abort=True):
        """
        Args:
            message: What went wrong
            should_abort: Should we stop the entire workflow?
        """
        details = {"should_abort": should_abort}
        super().__init__(message, details)
        self.should_abort = should_abort


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def is_retryable(error):
    """
    Check if an error should be retried.
    
    Args:
        error: Any exception
        
    Returns:
        bool: True if we should retry
    
    This is the simple logic:
    - RetryableError → always retry
    - FatalError → never retry
    - Other AgentError → depends on the type
    - Unknown error → don't retry (be safe)
    """
    # Explicit retryable
    if isinstance(error, RetryableError):
        return True
    
    # Explicit non-retryable
    if isinstance(error, FatalError):
        return False
    
    if isinstance(error, ValidationError):
        return False  # Bad input won't fix itself
    
    # PlanningError might be retryable (LLM variability)
    if isinstance(error, PlanningError):
        return True
    
    # ExecutionError and ToolError - check the original error
    if isinstance(error, (ExecutionError, ToolError)):
        # Network-related errors are usually retryable
        original = getattr(error, 'original_error', None)
        if original:
            error_str = str(original).lower()
            retryable_keywords = ['timeout', 'connection', 'rate limit', 'temporary', '503', '504']
            return any(keyword in error_str for keyword in retryable_keywords)
        return False
    
    # Unknown errors - don't retry
    return False


def get_retry_delay(error, attempt):
    """
    Get how long to wait before retrying.
    
    Args:
        error: The error that occurred
        attempt: Which retry attempt this is (1, 2, 3...)
        
    Returns:
        float: Seconds to wait
    
    Uses EXPONENTIAL BACKOFF:
    - 1st retry: 1 second
    - 2nd retry: 2 seconds  
    - 3rd retry: 4 seconds
    - 4th retry: 8 seconds
    
    This prevents hammering a failing service.
    """
    # If error specifies a delay, use it
    if isinstance(error, RetryableError) and error.retry_after:
        return error.retry_after
    
    # Exponential backoff: 2^(attempt-1)
    # attempt 1 → 1 sec, attempt 2 → 2 sec, attempt 3 → 4 sec
    base_delay = 1.0
    delay = base_delay * (2 ** (attempt - 1))
    
    # Cap at 30 seconds
    return min(delay, 30.0)


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    # Example 1: Create and catch a validation error
    try:
        raise ValidationError(
            "Invalid action type",
            field="action",
            value="delete_everything"
        )
    except ValidationError as e:
        print(f"Validation failed: {e.message}")
        print(f"  Field: {e.field}")
        print(f"  Value: {e.value}")
        print(f"  Retryable: {is_retryable(e)}")
        print()
    
    # Example 2: Retryable error
    try:
        raise RetryableError(
            "API rate limit exceeded",
            retry_after=5,
            max_retries=3
        )
    except RetryableError as e:
        print(f"Retryable error: {e.message}")
        print(f"  Retry after: {e.retry_after} seconds")
        print(f"  Max retries: {e.max_retries}")
        print(f"  Retryable: {is_retryable(e)}")
        print()
    
    # Example 3: Fatal error
    try:
        raise FatalError("Invalid API key", should_abort=True)
    except FatalError as e:
        print(f"Fatal error: {e.message}")
        print(f"  Should abort: {e.should_abort}")
        print(f"  Retryable: {is_retryable(e)}")
        print()
    
    # Example 4: Check retry delays
    print("Exponential backoff delays:")
    for attempt in range(1, 6):
        delay = get_retry_delay(Exception("test"), attempt)
        print(f"  Attempt {attempt}: {delay} seconds")
