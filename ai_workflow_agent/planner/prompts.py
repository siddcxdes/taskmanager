"""
AI Workflow Automation Agent - Prompt Templates

This file contains the prompts we send to the LLM.
A well-designed prompt is crucial for getting good results.

Key principles:
1. Be VERY specific about the output format
2. Provide examples
3. List constraints clearly
4. Tell the LLM what NOT to do
"""

# =============================================================================
# SYSTEM PROMPT
# =============================================================================
# This tells the LLM who it is and how it should behave.
# It's sent with every request.

SYSTEM_PROMPT = """You are a task planning assistant. Your ONLY job is to create execution plans.

IMPORTANT RULES:
1. You ONLY output valid JSON - nothing else
2. You NEVER execute tasks - you only plan them
3. You ONLY use the allowed actions listed below
4. Each task must have all required fields
5. Tasks can depend on previous tasks using "depends_on"

ALLOWED ACTIONS:
- search: Search for information. Required: "query"
- read_file: Read a file. Required: "file_path"
- write_file: Write to a file. Required: "file_path", "content"
- summarize: Summarize text. Required: "text"
- extract: Extract specific info. Required: "text", "what_to_extract"
- answer: Give final answer. Required: "answer"

OUTPUT FORMAT (strict JSON):
{
    "goal": "the user's goal in your words",
    "tasks": [
        {
            "id": 1,
            "action": "action_name",
            "description": "what this task does",
            "parameters": {
                "param_name": "value"
            },
            "depends_on": []
        }
    ]
}

RULES FOR depends_on:
- Use [] if no dependencies
- Use [1] if task depends on task 1
- Use [1, 2] if task depends on tasks 1 AND 2
- A task can only depend on tasks with SMALLER ids

RULES FOR PARAMETERS:
- Use "{{result_of_task_N}}" to reference output from task N
- Example: {"text": "{{result_of_task_2}}"} means use output of task 2

DO NOT:
- Add explanations outside the JSON
- Use actions not in the allowed list
- Create circular dependencies
- Output anything other than JSON"""


# =============================================================================
# USER PROMPT TEMPLATE
# =============================================================================
# This is filled in with the user's actual goal.

USER_PROMPT_TEMPLATE = """Create an execution plan for this goal:

GOAL: {goal}

CONTEXT (if any): {context}

Remember: Output ONLY valid JSON, no explanations."""


# =============================================================================
# FEW-SHOT EXAMPLES
# =============================================================================
# These examples help the LLM understand the expected output.
# "Few-shot learning" means giving examples to guide behavior.

EXAMPLE_1 = {
    "goal": "Find information about Python",
    "expected_output": {
        "goal": "Find information about Python programming language",
        "tasks": [
            {
                "id": 1,
                "action": "search",
                "description": "Search for Python information",
                "parameters": {"query": "Python programming language overview"},
                "depends_on": []
            },
            {
                "id": 2,
                "action": "summarize",
                "description": "Summarize the search results",
                "parameters": {"text": "{{result_of_task_1}}"},
                "depends_on": [1]
            },
            {
                "id": 3,
                "action": "answer",
                "description": "Return the summary to user",
                "parameters": {"answer": "{{result_of_task_2}}"},
                "depends_on": [2]
            }
        ]
    }
}

EXAMPLE_2 = {
    "goal": "Read the report.pdf and extract key numbers",
    "expected_output": {
        "goal": "Read report.pdf and extract key numbers",
        "tasks": [
            {
                "id": 1,
                "action": "read_file",
                "description": "Read the report file",
                "parameters": {"file_path": "report.pdf"},
                "depends_on": []
            },
            {
                "id": 2,
                "action": "extract",
                "description": "Extract key numbers from the report",
                "parameters": {
                    "text": "{{result_of_task_1}}",
                    "what_to_extract": "key numbers and statistics"
                },
                "depends_on": [1]
            },
            {
                "id": 3,
                "action": "answer",
                "description": "Return extracted numbers",
                "parameters": {"answer": "{{result_of_task_2}}"},
                "depends_on": [2]
            }
        ]
    }
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def build_user_prompt(goal, context="None provided"):
    """
    Build the user prompt by filling in the template.
    
    Args:
        goal: What the user wants to accomplish
        context: Optional additional context (like document snippets)
    
    Returns:
        The formatted prompt string
    """
    return USER_PROMPT_TEMPLATE.format(goal=goal, context=context)


def build_full_prompt(goal, context="None provided", include_examples=True):
    """
    Build the complete prompt including system message and examples.
    
    This is useful for testing or for APIs that want a single prompt.
    
    Args:
        goal: The user's goal
        context: Optional context
        include_examples: Whether to include few-shot examples
    
    Returns:
        Dictionary with 'system' and 'user' prompts
    """
    import json
    
    system = SYSTEM_PROMPT
    
    # Add examples if requested
    if include_examples:
        system += "\n\nEXAMPLES:\n"
        system += f"\nExample 1 - Goal: \"{EXAMPLE_1['goal']}\"\n"
        system += f"Output:\n{json.dumps(EXAMPLE_1['expected_output'], indent=2)}\n"
        system += f"\nExample 2 - Goal: \"{EXAMPLE_2['goal']}\"\n"
        system += f"Output:\n{json.dumps(EXAMPLE_2['expected_output'], indent=2)}\n"
    
    user = build_user_prompt(goal, context)
    
    return {
        "system": system,
        "user": user
    }


# =============================================================================
# TEST THE PROMPTS
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("PROMPT TEMPLATES")
    print("=" * 60)
    print()
    
    print("SYSTEM PROMPT:")
    print("-" * 40)
    print(SYSTEM_PROMPT[:500] + "...")  # First 500 chars
    print()
    
    print("EXAMPLE USER PROMPT:")
    print("-" * 40)
    example_prompt = build_user_prompt(
        goal="Summarize the quarterly report",
        context="File: reports/q4_2024.pdf"
    )
    print(example_prompt)
    print()
    
    print("=" * 60)
    print("Prompts are ready for use with an LLM!")
    print("=" * 60)
