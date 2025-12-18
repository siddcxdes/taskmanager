"""
Agent Interface
Connects the UI to the backend components (planner, executor, memory).

This module provides a simple API for the UI to interact with:
- Send user messages
- Get agent responses
- View execution results
- Access conversation history

WHY A SEPARATE INTERFACE?
-------------------------
The UI shouldn't know about all the internal components.
This interface provides a clean, simple API:
    
    agent = AgentInterface()
    response = agent.process_message("Analyze sales data")
    
Instead of the UI having to:
    planner = Planner()
    plan = planner.create_plan(...)
    executor = Executor()
    result = executor.execute(plan)
    memory.store(...)
    # etc...
"""

import os
import sys
from datetime import datetime
from typing import Optional, Dict, Any, List

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from planner import Planner
from executor import Executor
from executor.robust_executor import RobustExecutor
from memory import MemoryManager
from validator import validate_plan


class AgentResponse:
    """
    Response from the agent to display in the UI.
    
    Contains:
    - message: The text response to show the user
    - plan: The execution plan (if one was created)
    - result: The execution result (if plan was executed)
    - error: Any error that occurred
    """
    
    def __init__(
        self,
        message: str,
        plan: Optional[Dict] = None,
        result: Optional[Dict] = None,
        error: Optional[str] = None,
        metadata: Optional[Dict] = None
    ):
        self.message = message
        self.plan = plan
        self.result = result
        self.error = error
        self.metadata = metadata or {}
        self.timestamp = datetime.now().isoformat()
    
    @property
    def success(self) -> bool:
        """Check if the response indicates success."""
        return self.error is None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for display."""
        return {
            "message": self.message,
            "plan": self.plan,
            "result": self.result,
            "error": self.error,
            "metadata": self.metadata,
            "timestamp": self.timestamp,
            "success": self.success
        }


class AgentInterface:
    """
    Main interface for interacting with the AI agent.
    
    This class:
    1. Manages conversation memory
    2. Creates plans from user requests
    3. Executes plans using tools
    4. Returns formatted responses
    
    Usage:
        agent = AgentInterface()
        
        # Simple usage
        response = agent.process_message("Calculate 2 + 2")
        print(response.message)
        
        # With conversation history
        agent.process_message("My budget is $50,000")
        agent.process_message("What was my budget?")  # Remembers context
    """
    
    def __init__(
        self,
        use_mock: bool = True,
        use_robust_executor: bool = True,
        memory_file: str = None,
        verbose: bool = False
    ):
        """
        Initialize the agent interface.
        
        Args:
            use_mock: Use mock LLM (True) or real OpenAI (False)
            use_robust_executor: Use executor with error handling
            memory_file: Path to persistent memory file
            verbose: Print debug information
        """
        self.use_mock = use_mock
        self.verbose = verbose
        
        # Initialize components
        provider = "mock" if use_mock else "openai"
        self.planner = Planner(provider=provider)
        
        if use_robust_executor:
            self.executor = RobustExecutor(verbose=verbose)
        else:
            self.executor = Executor(verbose=verbose)
        
        # Initialize memory
        memory_path = memory_file or os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "data",
            "agent_memory.json"
        )
        self.memory = MemoryManager(long_term_path=memory_path)
        
        # Track conversation for display
        self.conversation_history: List[Dict] = []
    
    def process_message(self, user_message: str, execute: bool = True) -> AgentResponse:
        """
        Process a user message and return a response.
        
        Args:
            user_message: The user's input
            execute: Whether to execute the plan (True) or just create it
            
        Returns:
            AgentResponse with the result
        """
        # Store user message in memory
        self.memory.add_user_message(user_message)
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
            "timestamp": datetime.now().isoformat()
        })
        
        if self.verbose:
            print(f"\n📥 User: {user_message}")
        
        try:
            # Get conversation context for the planner
            context = self.memory.get_full_context()
            
            # Create a plan
            plan = self.planner.create_plan(user_message, context=context)
            
            if self.verbose:
                print(f"📋 Plan created: {plan.get('name', 'unnamed')}")
            
            # Validate the plan
            is_valid, errors = validate_plan(plan)
            if not is_valid:
                error_msg = f"Invalid plan: {', '.join(errors)}"
                response = AgentResponse(
                    message="I couldn't create a valid plan for that request.",
                    error=error_msg,
                    plan=plan
                )
                self._store_response(response)
                return response
            
            # Execute if requested
            if execute:
                result = self.executor.execute(plan)
                
                # Build response message
                if result.success:
                    message = self._build_success_message(plan, result)
                else:
                    message = self._build_failure_message(plan, result)
                
                response = AgentResponse(
                    message=message,
                    plan=plan,
                    result=result.to_dict(),
                    metadata={"executed": True}
                )
            else:
                # Just return the plan without executing
                message = self._build_plan_message(plan)
                response = AgentResponse(
                    message=message,
                    plan=plan,
                    metadata={"executed": False}
                )
            
            self._store_response(response)
            return response
            
        except Exception as e:
            error_msg = f"Error processing request: {str(e)}"
            if self.verbose:
                print(f"❌ Error: {error_msg}")
            
            response = AgentResponse(
                message="Sorry, I encountered an error processing your request.",
                error=error_msg
            )
            self._store_response(response)
            return response
    
    def _build_success_message(self, plan: Dict, result) -> str:
        """Build a success message from the execution result."""
        task_count = result.total_tasks
        plan_name = plan.get("name", "your request")
        
        # Get the outputs
        outputs = []
        for task_result in result.task_results:
            if task_result.success and task_result.output:
                outputs.append(str(task_result.output))
        
        if outputs:
            output_text = "\n".join(f"• {o}" for o in outputs)
            return f"✅ Completed {plan_name}!\n\nResults:\n{output_text}"
        else:
            return f"✅ Completed {plan_name} ({task_count} tasks executed)"
    
    def _build_failure_message(self, plan: Dict, result) -> str:
        """Build a failure message from the execution result."""
        failed = result.failed_tasks
        total = result.total_tasks
        
        # Get error messages
        errors = []
        for task_result in result.task_results:
            if not task_result.success and task_result.error:
                errors.append(f"{task_result.task_id}: {task_result.error}")
        
        error_text = "\n".join(f"• {e}" for e in errors) if errors else "Unknown error"
        return f"❌ Plan failed ({failed}/{total} tasks failed)\n\nErrors:\n{error_text}"
    
    def _build_plan_message(self, plan: Dict) -> str:
        """Build a message showing the plan without executing."""
        name = plan.get("name", "Plan")
        goal = plan.get("goal", "")
        tasks = plan.get("tasks", [])
        
        task_list = "\n".join(
            f"  {i+1}. {t.get('description', t.get('action', 'Unknown'))}"
            for i, t in enumerate(tasks)
        )
        
        return f"📋 **{name}**\n\nGoal: {goal}\n\nTasks:\n{task_list}"
    
    def _store_response(self, response: AgentResponse):
        """Store the response in memory and history."""
        self.memory.add_assistant_message(response.message)
        self.conversation_history.append({
            "role": "assistant",
            "content": response.message,
            "timestamp": response.timestamp,
            "success": response.success
        })
    
    def get_conversation_history(self) -> List[Dict]:
        """Get the full conversation history."""
        return self.conversation_history.copy()
    
    def clear_conversation(self):
        """Clear the conversation history."""
        self.conversation_history = []
        self.memory.clear_conversation()
        if self.verbose:
            print("🗑️ Conversation cleared")
    
    def store_fact(self, key: str, value: str, category: str = "user_info"):
        """Store a fact in long-term memory."""
        self.memory.remember(key, value, category=category)
        if self.verbose:
            print(f"💾 Stored: {key} = {value}")
    
    def recall_fact(self, key: str) -> Optional[str]:
        """Recall a fact from long-term memory."""
        return self.memory.recall(key)
    
    def get_status(self) -> Dict:
        """Get the current status of the agent."""
        stats = self.memory.get_stats()
        return {
            "mode": "mock" if self.use_mock else "live",
            "conversation_length": len(self.conversation_history),
            "memory_entries": stats.get("long_term", {}).get("total", 0),
            "executor_type": type(self.executor).__name__
        }


# =============================================================================
# EXAMPLE USAGE
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("AGENT INTERFACE DEMONSTRATION")
    print("=" * 60)
    
    # Create agent
    agent = AgentInterface(use_mock=True, verbose=True)
    
    # Test 1: Simple calculation
    print("\n" + "-" * 40)
    print("Test 1: Simple request")
    print("-" * 40)
    
    response = agent.process_message("Calculate 25 * 4")
    print(f"\nResponse: {response.message}")
    
    # Test 2: Store and recall
    print("\n" + "-" * 40)
    print("Test 2: Memory")
    print("-" * 40)
    
    agent.store_fact("budget", "$50,000", category="financial")
    recalled = agent.recall_fact("budget")
    print(f"Stored and recalled: budget = {recalled}")
    
    # Test 3: Status
    print("\n" + "-" * 40)
    print("Test 3: Status")
    print("-" * 40)
    
    status = agent.get_status()
    print(f"Status: {status}")
    
    print("\n" + "=" * 60)
    print("Agent interface ready!")
