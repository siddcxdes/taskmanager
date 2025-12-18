"""
AI Workflow Automation Agent - Planner

The Planner takes a user's goal and creates a structured execution plan.
It uses an LLM (Large Language Model) to "think" about what steps are needed.

IMPORTANT: The Planner ONLY creates plans. It NEVER executes anything.

Flow:
1. User provides a goal
2. Planner sends goal + prompt to LLM
3. LLM returns JSON plan
4. Planner parses the JSON
5. Plan is returned for validation

We support multiple LLM providers:
- OpenAI (GPT-3.5, GPT-4)
- Mock (for testing without an API key)
"""

import json
import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from planner.prompts import SYSTEM_PROMPT, build_user_prompt, build_full_prompt


# =============================================================================
# PLANNER CLASS
# =============================================================================

class Planner:
    """
    The Planner creates execution plans from user goals.
    
    Usage:
        planner = Planner(provider="openai", api_key="your-key")
        plan = planner.create_plan("Summarize the report")
    """
    
    def __init__(self, provider="mock", api_key=None, model=None):
        """
        Initialize the Planner.
        
        Args:
            provider: Which LLM to use. Options: "openai", "mock"
            api_key: API key for the provider (not needed for mock)
            model: Which model to use (default depends on provider)
        """
        self.provider = provider
        self.api_key = api_key
        self.model = model
        
        # Set defaults based on provider
        if provider == "openai" and model is None:
            self.model = "gpt-3.5-turbo"
        
        # Validate configuration
        if provider == "openai" and not api_key:
            print("⚠️  Warning: OpenAI provider selected but no API key provided.")
            print("   Falling back to mock provider for testing.")
            self.provider = "mock"
    
    def create_plan(self, goal, context=None):
        """
        Create an execution plan for a goal.
        
        Args:
            goal: What the user wants to accomplish (string)
            context: Optional additional context (string)
        
        Returns:
            A dictionary containing the plan, or None if failed
            
        Example:
            plan = planner.create_plan("Find and summarize the Q4 report")
            # Returns: {"goal": "...", "tasks": [...]}
        """
        print(f"📝 Creating plan for goal: {goal}")
        print(f"   Provider: {self.provider}")
        
        # Build the prompt
        context_str = context if context else "None provided"
        
        # Call the appropriate provider
        if self.provider == "openai":
            response = self._call_openai(goal, context_str)
        elif self.provider == "mock":
            response = self._call_mock(goal, context_str)
        else:
            print(f"❌ Unknown provider: {self.provider}")
            return None
        
        # Parse the JSON response
        plan = self._parse_response(response)
        
        return plan
    
    def _call_openai(self, goal, context):
        """
        Call OpenAI's API to generate a plan.
        
        This requires the 'openai' package to be installed.
        """
        try:
            from openai import OpenAI
        except ImportError:
            print("❌ OpenAI package not installed.")
            print("   Run: pip install openai")
            return None
        
        client = OpenAI(api_key=self.api_key)
        
        user_prompt = build_user_prompt(goal, context)
        
        try:
            response = client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.2  # Low temperature = more predictable output
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            print(f"❌ OpenAI API error: {e}")
            return None
    
    def _call_mock(self, goal, context):
        """
        Return a mock response for testing without an API.
        
        This creates a simple but valid plan based on keywords in the goal.
        """
        print("   Using mock LLM (no API call)")
        
        # Analyze the goal to create a sensible mock plan
        goal_lower = goal.lower()
        
        tasks = []
        task_id = 1
        
        # If goal mentions calculating
        if any(word in goal_lower for word in ["calculate", "compute", "math", "+", "-", "*", "/", "add", "subtract", "multiply", "divide"]):
            # Extract the expression from the goal
            expression = goal.replace("Calculate", "").replace("calculate", "").strip()
            if not expression:
                expression = "1 + 1"
            tasks.append({
                "id": task_id,
                "action": "calculate",
                "description": f"Calculate: {expression}",
                "parameters": {"expression": expression},
                "depends_on": []
            })
            task_id += 1
        
        # If goal mentions searching/finding
        elif any(word in goal_lower for word in ["find", "search", "look for"]):
            tasks.append({
                "id": task_id,
                "action": "search_web",
                "description": f"Search for relevant information",
                "parameters": {"query": goal},
                "depends_on": []
            })
            task_id += 1
        
        # If goal mentions reading a file
        if any(word in goal_lower for word in ["read", "open", "file", "document", "report", "pdf"]):
            # Try to extract filename from goal
            file_path = "document.txt"
            if "report" in goal_lower:
                file_path = "report.pdf"
            
            tasks.append({
                "id": task_id,
                "action": "read_file",
                "description": f"Read the file",
                "parameters": {"file_path": file_path},
                "depends_on": [task_id - 1] if task_id > 1 else []
            })
            task_id += 1
        
        # If goal mentions summarizing
        if any(word in goal_lower for word in ["summarize", "summary", "brief"]):
            prev_task = task_id - 1 if task_id > 1 else None
            tasks.append({
                "id": task_id,
                "action": "summarize",
                "description": "Summarize the content",
                "parameters": {"text": f"{{{{result_of_task_{prev_task}}}}}" if prev_task else "Content to summarize"},
                "depends_on": [prev_task] if prev_task else []
            })
            task_id += 1
        
        # If goal mentions extracting
        if any(word in goal_lower for word in ["extract", "get", "pull out", "find numbers"]):
            prev_task = task_id - 1 if task_id > 1 else None
            tasks.append({
                "id": task_id,
                "action": "extract",
                "description": "Extract key information",
                "parameters": {
                    "text": f"{{{{result_of_task_{prev_task}}}}}" if prev_task else "Content to extract from",
                    "what_to_extract": "key information"
                },
                "depends_on": [prev_task] if prev_task else []
            })
            task_id += 1
        
        # If goal mentions writing
        if any(word in goal_lower for word in ["write", "save", "create file"]):
            prev_task = task_id - 1 if task_id > 1 else None
            tasks.append({
                "id": task_id,
                "action": "write_file",
                "description": "Write output to file",
                "parameters": {
                    "file_path": "output.txt",
                    "content": f"{{{{result_of_task_{prev_task}}}}}" if prev_task else "Content to write"
                },
                "depends_on": [prev_task] if prev_task else []
            })
            task_id += 1
        
        # If goal mentions listing files
        if any(word in goal_lower for word in ["list files", "list directory", "show files", "dir"]):
            tasks.append({
                "id": task_id,
                "action": "list_files",
                "description": "List files in directory",
                "parameters": {"directory": "."},
                "depends_on": []
            })
            task_id += 1
        
        # If no specific tasks detected, create a simple search + answer
        if len(tasks) == 0:
            tasks = [
                {
                    "id": 1,
                    "action": "search_web",
                    "description": "Search for information about the goal",
                    "parameters": {"query": goal},
                    "depends_on": []
                }
            ]
            task_id = 2
        
        # Build the complete plan (no "answer" task since we don't have that tool)
        plan = {
            "goal": goal,
            "tasks": tasks
        }
        
        # Return as JSON string (like a real API would)
        return json.dumps(plan)
    
    def _parse_response(self, response):
        """
        Parse the LLM response into a Python dictionary.
        
        The LLM should return JSON, but sometimes it adds extra text.
        This function tries to extract just the JSON part.
        """
        if response is None:
            return None
        
        # Try to parse directly first
        try:
            return json.loads(response)
        except json.JSONDecodeError:
            pass
        
        # Try to find JSON in the response (LLM sometimes adds text around it)
        try:
            # Find the first { and last }
            start = response.find('{')
            end = response.rfind('}') + 1
            
            if start != -1 and end > start:
                json_str = response[start:end]
                return json.loads(json_str)
        except json.JSONDecodeError:
            pass
        
        print("❌ Could not parse LLM response as JSON")
        print(f"   Response was: {response[:200]}...")
        return None


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

def create_plan(goal, context=None, provider="mock", api_key=None):
    """
    Convenience function to create a plan without instantiating Planner.
    
    Args:
        goal: What to accomplish
        context: Optional context
        provider: "openai" or "mock"
        api_key: API key for provider
    
    Returns:
        Plan dictionary or None
    """
    planner = Planner(provider=provider, api_key=api_key)
    return planner.create_plan(goal, context)


# =============================================================================
# TEST THE PLANNER
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING THE PLANNER")
    print("=" * 60)
    print()
    
    # Test with mock provider (no API needed)
    planner = Planner(provider="mock")
    
    # Test 1: Simple search
    print("TEST 1: Simple search goal")
    print("-" * 40)
    plan = planner.create_plan("Find information about machine learning")
    if plan:
        print("Plan created:")
        print(json.dumps(plan, indent=2))
    print()
    
    # Test 2: Read and summarize
    print("TEST 2: Read and summarize")
    print("-" * 40)
    plan = planner.create_plan("Read the quarterly report and summarize it")
    if plan:
        print("Plan created:")
        print(json.dumps(plan, indent=2))
    print()
    
    # Test 3: Extract information
    print("TEST 3: Extract information")
    print("-" * 40)
    plan = planner.create_plan("Read the report.pdf and extract key numbers")
    if plan:
        print("Plan created:")
        print(json.dumps(plan, indent=2))
    print()
    
    print("=" * 60)
    print("PLANNER TESTS COMPLETE")
    print("=" * 60)
