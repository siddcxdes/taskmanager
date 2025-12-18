"""
AI Workflow Automation Agent - JSON Schema

This file defines the EXACT format of data the Planner must output.
Think of it as a "form" that the Planner fills out.

The Validator will check that the Planner's output matches this schema.
The Executor will only run plans that passed validation.
"""

# =============================================================================
# WHAT IS A TASK?
# =============================================================================
# A task is ONE action the agent will perform.
# 
# Example task:
# {
#     "id": 1,
#     "action": "search",
#     "description": "Find sales report in documents",
#     "parameters": {
#         "query": "sales report Q4 2024"
#     },
#     "depends_on": []
# }

# Required fields in every task
TASK_REQUIRED_FIELDS = ["id", "action", "description", "parameters"]

# Optional fields (can be missing)
TASK_OPTIONAL_FIELDS = ["depends_on"]


# =============================================================================
# WHAT IS A PLAN?
# =============================================================================
# A plan is a LIST of tasks, plus some metadata.
#
# Example plan:
# {
#     "goal": "Summarize the sales report",
#     "tasks": [
#         { task 1 },
#         { task 2 },
#         { task 3 }
#     ]
# }

PLAN_REQUIRED_FIELDS = ["goal", "tasks"]


# =============================================================================
# ALLOWED ACTIONS AND THEIR PARAMETERS
# =============================================================================
# Each action has specific parameters it accepts.
# This prevents the Planner from making up random parameters.
# These must match the tools in tools/ directory.

ALLOWED_ACTIONS = {
    # File operations
    "read_file": {
        "description": "Read contents of a file",
        "required_params": ["path"],
        "optional_params": [],
        "example": {
            "action": "read_file",
            "parameters": {"path": "reports/sales.pdf"}
        }
    },
    
    "write_file": {
        "description": "Write content to a file",
        "required_params": ["path", "content"],
        "optional_params": [],
        "example": {
            "action": "write_file",
            "parameters": {
                "path": "output/summary.txt",
                "content": "Sales increased by 15%..."
            }
        }
    },
    
    "list_files": {
        "description": "List files in a directory",
        "required_params": ["path"],
        "optional_params": ["recursive"],
        "example": {
            "action": "list_files",
            "parameters": {"path": "data/documents"}
        }
    },
    
    # Computation
    "calculate": {
        "description": "Safely evaluate a mathematical expression",
        "required_params": ["expression"],
        "optional_params": [],
        "example": {
            "action": "calculate",
            "parameters": {"expression": "2 + 2 * 10"}
        }
    },
    
    # Web/API operations
    "search_web": {
        "description": "Search the web for information",
        "required_params": ["query"],
        "optional_params": ["max_results"],
        "example": {
            "action": "search_web",
            "parameters": {"query": "python programming"}
        }
    },
    
    "send_email": {
        "description": "Send an email",
        "required_params": ["to", "subject", "body"],
        "optional_params": [],
        "example": {
            "action": "send_email",
            "parameters": {
                "to": "user@example.com",
                "subject": "Report Ready",
                "body": "Your report is ready."
            }
        }
    },
    
    "call_api": {
        "description": "Make an HTTP API call",
        "required_params": ["url"],
        "optional_params": ["method", "data"],
        "example": {
            "action": "call_api",
            "parameters": {"url": "https://api.example.com/data"}
        }
    },
    
    # Text operations (TODO: implement tools for these)
    "summarize": {
        "description": "Summarize given text",
        "required_params": ["text"],
        "optional_params": ["max_length"],
        "example": {
            "action": "summarize",
            "parameters": {"text": "Long document text here..."}
        }
    },
    
    "extract": {
        "description": "Extract specific information from text",
        "required_params": ["text", "what_to_extract"],
        "optional_params": [],
        "example": {
            "action": "extract",
            "parameters": {
                "text": "Revenue was $1.2M in Q4...",
                "what_to_extract": "revenue figures"
            }
        }
    },
    
    "answer": {
        "description": "Provide final answer to user",
        "required_params": ["answer"],
        "optional_params": [],
        "example": {
            "action": "answer",
            "parameters": {"answer": "The quarterly revenue was $1.2M"}
        }
    }
}


# =============================================================================
# EXAMPLE: A COMPLETE VALID PLAN
# =============================================================================

EXAMPLE_PLAN = {
    "goal": "Find and summarize the Q4 sales report",
    "tasks": [
        {
            "id": 1,
            "action": "search",
            "description": "Search for Q4 sales report in documents",
            "parameters": {
                "query": "Q4 sales report 2024"
            },
            "depends_on": []
        },
        {
            "id": 2,
            "action": "read_file",
            "description": "Read the sales report file",
            "parameters": {
                "file_path": "{{result_of_task_1}}"
            },
            "depends_on": [1]
        },
        {
            "id": 3,
            "action": "summarize",
            "description": "Summarize the sales report content",
            "parameters": {
                "text": "{{result_of_task_2}}"
            },
            "depends_on": [2]
        },
        {
            "id": 4,
            "action": "answer",
            "description": "Return the summary to the user",
            "parameters": {
                "answer": "{{result_of_task_3}}"
            },
            "depends_on": [3]
        }
    ]
}


# =============================================================================
# HELPER FUNCTION: Get action info
# =============================================================================

def get_action_info(action_name):
    """
    Get information about a specific action.
    
    Args:
        action_name: The name of the action (e.g., "search")
    
    Returns:
        Dictionary with action details, or None if action not found
    """
    return ALLOWED_ACTIONS.get(action_name, None)


def get_all_action_names():
    """
    Get a list of all allowed action names.
    
    Returns:
        List of action names like ["search", "read_file", ...]
    """
    return list(ALLOWED_ACTIONS.keys())


def print_schema_summary():
    """
    Print a human-readable summary of the schema.
    Useful for debugging and understanding.
    """
    print("=" * 60)
    print("JSON SCHEMA SUMMARY")
    print("=" * 60)
    print()
    
    print("PLAN STRUCTURE:")
    print("-" * 40)
    print("""
{
    "goal": "What the user wants to achieve",
    "tasks": [
        {
            "id": 1,
            "action": "action_name",
            "description": "What this task does",
            "parameters": { ... },
            "depends_on": [list of task IDs]
        },
        ...
    ]
}
    """)
    
    print("ALLOWED ACTIONS:")
    print("-" * 40)
    
    for action_name, action_info in ALLOWED_ACTIONS.items():
        print(f"\n  {action_name}:")
        print(f"    Description: {action_info['description']}")
        print(f"    Required: {action_info['required_params']}")
        print(f"    Optional: {action_info['optional_params']}")
    
    print()


# =============================================================================
# RUN THIS FILE DIRECTLY TO SEE THE SCHEMA
# =============================================================================

if __name__ == "__main__":
    print_schema_summary()
    
    print("=" * 60)
    print("EXAMPLE VALID PLAN:")
    print("=" * 60)
    
    import json
    print(json.dumps(EXAMPLE_PLAN, indent=2))
