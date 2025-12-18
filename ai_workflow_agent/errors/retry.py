"""
Retry Logic with Exponential Backoff

WHAT IS RETRY LOGIC?
--------------------
When something fails, sometimes trying again works:
- Network was temporarily down
- Server was briefly overloaded
- Rate limit just needs a short wait

WHAT IS EXPONENTIAL BACKOFF?
----------------------------
Instead of retrying immediately:
- 1st retry: wait 1 second
- 2nd retry: wait 2 seconds
- 3rd retry: wait 4 seconds
- 4th retry: wait 8 seconds

Why? If a server is overloaded, hammering it with requests makes it worse.
Waiting longer each time gives it a chance to recover.

VISUALIZED:
-----------
    Attempt 1: FAIL
        └── wait 1s ──→ Attempt 2: FAIL
                           └── wait 2s ──→ Attempt 3: FAIL
                                              └── wait 4s ──→ Attempt 4: SUCCESS! ✓
"""

import time
from typing import Callable, Any, List, Type


class RetryConfig:
    """
    Configuration for retry behavior.
    
    This class holds all the settings for how retries should work.
    Think of it as a "recipe" for retrying.
    """
    
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        exponential_base: float = 2.0,
        retryable_exceptions: List[Type[Exception]] = None
    ):
        """
        Args:
            max_retries: Maximum number of retry attempts (default: 3)
            base_delay: Initial delay in seconds (default: 1.0)
            max_delay: Maximum delay between retries (default: 30.0)
            exponential_base: Multiplier for each retry (default: 2.0)
            retryable_exceptions: List of exception types to retry on
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        
        # Default: retry on common temporary errors
        if retryable_exceptions is None:
            self.retryable_exceptions = [
                ConnectionError,
                TimeoutError,
            ]
        else:
            self.retryable_exceptions = retryable_exceptions
    
    def get_delay(self, attempt: int) -> float:
        """
        Calculate delay for a given attempt number.
        
        Args:
            attempt: Which attempt this is (1, 2, 3...)
            
        Returns:
            Delay in seconds
            
        Formula: base_delay * (exponential_base ^ (attempt - 1))
        
        Example with defaults (base=1, exponential_base=2):
            Attempt 1: 1 * 2^0 = 1 second
            Attempt 2: 1 * 2^1 = 2 seconds
            Attempt 3: 1 * 2^2 = 4 seconds
            Attempt 4: 1 * 2^3 = 8 seconds
        """
        delay = self.base_delay * (self.exponential_base ** (attempt - 1))
        return min(delay, self.max_delay)
    
    def should_retry(self, exception: Exception) -> bool:
        """
        Check if we should retry for this exception.
        
        Args:
            exception: The exception that occurred
            
        Returns:
            True if we should retry
        """
        # Check if it's one of our retryable exception types
        for exc_type in self.retryable_exceptions:
            if isinstance(exception, exc_type):
                return True
        
        # Check for RetryableError from our base module
        # Import here to avoid circular imports
        from errors.base import RetryableError, is_retryable
        
        if isinstance(exception, RetryableError):
            return True
        
        # Use our helper function for other errors
        return is_retryable(exception)


class RetryResult:
    """
    Result of a retry operation.
    
    Contains:
    - success: Did it eventually work?
    - value: The return value (if successful)
    - attempts: How many attempts were made
    - errors: List of errors from failed attempts
    - final_error: The last error (if all retries failed)
    """
    
    def __init__(self):
        self.success = False
        self.value = None
        self.attempts = 0
        self.errors = []
        self.final_error = None
    
    def __repr__(self):
        if self.success:
            return f"RetryResult(success=True, attempts={self.attempts})"
        else:
            return f"RetryResult(success=False, attempts={self.attempts}, error={self.final_error})"


def retry_with_backoff(
    func: Callable,
    args: tuple = None,
    kwargs: dict = None,
    config: RetryConfig = None,
    on_retry: Callable = None
) -> RetryResult:
    """
    Execute a function with retry logic.
    
    Args:
        func: The function to call
        args: Positional arguments for the function
        kwargs: Keyword arguments for the function
        config: RetryConfig (uses defaults if not provided)
        on_retry: Callback function called on each retry (for logging)
        
    Returns:
        RetryResult with success status and value or error
        
    Example:
        def flaky_api_call():
            # This might fail sometimes
            response = requests.get("https://api.example.com")
            return response.json()
        
        result = retry_with_backoff(flaky_api_call)
        if result.success:
            print(result.value)
        else:
            print(f"Failed after {result.attempts} attempts")
    """
    # Use default config if not provided
    if config is None:
        config = RetryConfig()
    
    # Default empty args/kwargs
    if args is None:
        args = ()
    if kwargs is None:
        kwargs = {}
    
    # Create result object
    result = RetryResult()
    
    # Try the function up to max_retries + 1 times
    # (first attempt + max_retries retries)
    total_attempts = config.max_retries + 1
    
    for attempt in range(1, total_attempts + 1):
        result.attempts = attempt
        
        try:
            # Try to call the function
            value = func(*args, **kwargs)
            
            # Success!
            result.success = True
            result.value = value
            return result
            
        except Exception as e:
            # Record this error
            result.errors.append(e)
            result.final_error = e
            
            # Is this our last attempt?
            if attempt >= total_attempts:
                # No more retries
                return result
            
            # Should we retry this error?
            if not config.should_retry(e):
                # Error is not retryable, give up
                return result
            
            # Calculate delay
            delay = config.get_delay(attempt)
            
            # Call the on_retry callback if provided
            if on_retry:
                on_retry(attempt, e, delay)
            
            # Wait before retrying
            time.sleep(delay)
    
    return result


def retry_decorator(config: RetryConfig = None):
    """
    Decorator version of retry_with_backoff.
    
    Use this to make any function automatically retry on failure.
    
    Example:
        @retry_decorator(RetryConfig(max_retries=5))
        def fetch_data():
            return requests.get("https://api.example.com").json()
        
        # Now fetch_data will automatically retry up to 5 times
        result = fetch_data()  # Returns RetryResult
    """
    if config is None:
        config = RetryConfig()
    
    def decorator(func):
        def wrapper(*args, **kwargs):
            return retry_with_backoff(func, args, kwargs, config)
        return wrapper
    
    return decorator


# =============================================================================
# SIMPLE RETRY FUNCTION (for beginners)
# =============================================================================

def simple_retry(func, max_attempts=3, delay=1.0):
    """
    A simpler version of retry for quick use.
    
    Args:
        func: Function to call (no arguments)
        max_attempts: How many times to try
        delay: Seconds to wait between attempts
        
    Returns:
        The function's return value
        
    Raises:
        The last exception if all attempts fail
        
    Example:
        def risky_operation():
            return do_something_that_might_fail()
        
        try:
            result = simple_retry(risky_operation, max_attempts=3)
        except Exception as e:
            print(f"Failed after 3 attempts: {e}")
    """
    last_error = None
    
    for attempt in range(1, max_attempts + 1):
        try:
            return func()
        except Exception as e:
            last_error = e
            if attempt < max_attempts:
                print(f"  Attempt {attempt} failed: {e}")
                print(f"  Retrying in {delay} seconds...")
                time.sleep(delay)
    
    # All attempts failed
    raise last_error


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    import random
    
    print("=" * 60)
    print("RETRY LOGIC DEMONSTRATION")
    print("=" * 60)
    
    # Example 1: A function that fails randomly
    fail_count = 0
    
    def flaky_function():
        """This function fails 70% of the time."""
        global fail_count
        if random.random() < 0.7:  # 70% chance of failure
            fail_count += 1
            raise ConnectionError("Network temporarily unavailable")
        return "Success!"
    
    print("\n1. Testing flaky function with retry:")
    print("-" * 40)
    
    def log_retry(attempt, error, delay):
        print(f"   Attempt {attempt} failed: {error}")
        print(f"   Waiting {delay:.1f}s before retry...")
    
    result = retry_with_backoff(
        flaky_function,
        config=RetryConfig(max_retries=5, base_delay=0.1),  # Fast for demo
        on_retry=log_retry
    )
    
    if result.success:
        print(f"   ✓ Success after {result.attempts} attempts!")
        print(f"   Value: {result.value}")
    else:
        print(f"   ✗ Failed after {result.attempts} attempts")
        print(f"   Last error: {result.final_error}")
    
    # Example 2: RetryConfig delay calculation
    print("\n2. Exponential backoff delays:")
    print("-" * 40)
    
    config = RetryConfig(base_delay=1.0, exponential_base=2.0)
    for attempt in range(1, 6):
        delay = config.get_delay(attempt)
        print(f"   Attempt {attempt}: wait {delay:.1f} seconds")
    
    # Example 3: Simple retry
    print("\n3. Simple retry (easier API):")
    print("-" * 40)
    
    counter = 0
    def eventually_works():
        global counter
        counter += 1
        if counter < 3:
            raise ValueError(f"Not ready yet (attempt {counter})")
        return "Finally worked!"
    
    try:
        result = simple_retry(eventually_works, max_attempts=5, delay=0.1)
        print(f"   Result: {result}")
    except Exception as e:
        print(f"   Failed: {e}")
    
    print("\n" + "=" * 60)
    print("All examples completed!")
