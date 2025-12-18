"""
AI Workflow Automation Agent - Validator

This module checks if a plan is valid before execution.
It ensures:
1. The JSON structure is correct
2. All required fields are present
3. Only allowed actions are used
4. Parameters match what each action expects

Think of this as a "gatekeeper" - nothing gets executed unless it passes validation.
"""

# Import our schema definitions
import sys
import os

# Add parent directory to path so we can import schema
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from schema import (
    PLAN_REQUIRED_FIELDS,
    TASK_REQUIRED_FIELDS,
    TASK_OPTIONAL_FIELDS,
    ALLOWED_ACTIONS
)


def validate_plan(plan):
    """
    Validate a complete plan.
    
    Args:
        plan: A dictionary containing the plan
        
    Returns:
        A tuple: (is_valid, errors)
        - is_valid: True if plan is valid, False otherwise
        - errors: List of error messages (empty if valid)
    
    Example:
        is_valid, errors = validate_plan(my_plan)
        if is_valid:
            print("Plan is good!")
        else:
            print("Problems found:", errors)
    """
    errors = []
    
    # --------------------------------------------------
    # CHECK 1: Is it a dictionary?
    # --------------------------------------------------
    if not isinstance(plan, dict):
        errors.append("Plan must be a dictionary (JSON object)")
        return False, errors
    
    # --------------------------------------------------
    # CHECK 2: Does it have all required fields?
    # --------------------------------------------------
    for field in PLAN_REQUIRED_FIELDS:
        if field not in plan:
            errors.append(f"Missing required field: '{field}'")
    
    # If missing required fields, stop here
    if errors:
        return False, errors
    
    # --------------------------------------------------
    # CHECK 3: Is 'goal' a string?
    # --------------------------------------------------
    if not isinstance(plan["goal"], str):
        errors.append("'goal' must be a string")
    
    if isinstance(plan["goal"], str) and len(plan["goal"].strip()) == 0:
        errors.append("'goal' cannot be empty")
    
    # --------------------------------------------------
    # CHECK 4: Is 'tasks' a list?
    # --------------------------------------------------
    if not isinstance(plan["tasks"], list):
        errors.append("'tasks' must be a list")
        return False, errors
    
    if len(plan["tasks"]) == 0:
        errors.append("'tasks' cannot be empty - at least one task required")
        return False, errors
    
    # --------------------------------------------------
    # CHECK 5: Validate each task
    # --------------------------------------------------
    task_ids = []  # Keep track of IDs to check dependencies later
    
    for i, task in enumerate(plan["tasks"]):
        task_errors = validate_task(task, task_number=i+1)
        errors.extend(task_errors)
        
        # Collect task IDs
        if "id" in task:
            task_ids.append(task["id"])
    
    # --------------------------------------------------
    # CHECK 6: Validate dependencies
    # --------------------------------------------------
    for task in plan["tasks"]:
        if "depends_on" in task:
            dep_errors = validate_dependencies(task, task_ids)
            errors.extend(dep_errors)
    
    # --------------------------------------------------
    # RESULT
    # --------------------------------------------------
    is_valid = len(errors) == 0
    return is_valid, errors


def validate_task(task, task_number):
    """
    Validate a single task.
    
    Args:
        task: A dictionary containing one task
        task_number: Which task this is (for error messages)
        
    Returns:
        List of error messages (empty if valid)
    """
    errors = []
    prefix = f"Task {task_number}: "
    
    # --------------------------------------------------
    # CHECK 1: Is it a dictionary?
    # --------------------------------------------------
    if not isinstance(task, dict):
        errors.append(prefix + "must be a dictionary")
        return errors
    
    # --------------------------------------------------
    # CHECK 2: Does it have all required fields?
    # --------------------------------------------------
    for field in TASK_REQUIRED_FIELDS:
        if field not in task:
            errors.append(prefix + f"missing required field '{field}'")
    
    # If missing required fields, stop checking this task
    if errors:
        return errors
    
    # --------------------------------------------------
    # CHECK 3: Is 'id' a number?
    # --------------------------------------------------
    if not isinstance(task["id"], int):
        errors.append(prefix + "'id' must be an integer")
    
    # --------------------------------------------------
    # CHECK 4: Is 'action' valid?
    # --------------------------------------------------
    action = task["action"]
    
    if not isinstance(action, str):
        errors.append(prefix + "'action' must be a string")
    elif action not in ALLOWED_ACTIONS:
        allowed = list(ALLOWED_ACTIONS.keys())
        errors.append(prefix + f"'{action}' is not an allowed action. Allowed: {allowed}")
    else:
        # Action is valid, now check parameters
        param_errors = validate_parameters(task, task_number)
        errors.extend(param_errors)
    
    # --------------------------------------------------
    # CHECK 5: Is 'description' a string?
    # --------------------------------------------------
    if not isinstance(task["description"], str):
        errors.append(prefix + "'description' must be a string")
    
    return errors


def validate_parameters(task, task_number):
    """
    Validate that a task has the correct parameters for its action.
    
    Args:
        task: The task dictionary
        task_number: Which task this is (for error messages)
        
    Returns:
        List of error messages
    """
    errors = []
    prefix = f"Task {task_number}: "
    
    action = task["action"]
    params = task.get("parameters", {})
    
    # Get the action's parameter requirements
    action_info = ALLOWED_ACTIONS[action]
    required_params = action_info["required_params"]
    optional_params = action_info["optional_params"]
    all_allowed_params = required_params + optional_params
    
    # --------------------------------------------------
    # CHECK 1: Are all required parameters present?
    # --------------------------------------------------
    for param in required_params:
        if param not in params:
            errors.append(prefix + f"action '{action}' requires parameter '{param}'")
    
    # --------------------------------------------------
    # CHECK 2: Are there any unknown parameters?
    # --------------------------------------------------
    for param in params:
        if param not in all_allowed_params:
            errors.append(prefix + f"unknown parameter '{param}' for action '{action}'")
    
    return errors


def validate_dependencies(task, all_task_ids):
    """
    Validate that task dependencies reference valid task IDs.
    
    Args:
        task: The task dictionary
        all_task_ids: List of all task IDs in the plan
        
    Returns:
        List of error messages
    """
    errors = []
    
    depends_on = task.get("depends_on", [])
    
    # Check it's a list
    if not isinstance(depends_on, list):
        errors.append(f"Task {task['id']}: 'depends_on' must be a list")
        return errors
    
    # Check each dependency
    for dep_id in depends_on:
        if dep_id not in all_task_ids:
            errors.append(f"Task {task['id']}: depends on task {dep_id}, which doesn't exist")
        
        # Can't depend on itself
        if dep_id == task["id"]:
            errors.append(f"Task {task['id']}: cannot depend on itself")
        
        # Can't depend on future tasks (simple check: ID must be smaller)
        if isinstance(dep_id, int) and isinstance(task["id"], int):
            if dep_id >= task["id"]:
                errors.append(f"Task {task['id']}: cannot depend on task {dep_id} (must be earlier)")
    
    return errors


# =============================================================================
# PRETTY PRINTING VALIDATION RESULTS
# =============================================================================

def print_validation_result(is_valid, errors):
    """
    Print validation results in a nice format.
    """
    if is_valid:
        print("✅ VALIDATION PASSED")
        print("   Plan is valid and ready for execution.")
    else:
        print("❌ VALIDATION FAILED")
        print(f"   Found {len(errors)} error(s):")
        print()
        for i, error in enumerate(errors, 1):
            print(f"   {i}. {error}")
    print()


# =============================================================================
# TEST THE VALIDATOR
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING THE VALIDATOR")
    print("=" * 60)
    print()
    
    # --------------------------------------------------
    # TEST 1: Valid plan
    # --------------------------------------------------
    print("TEST 1: Valid Plan")
    print("-" * 40)
    
    valid_plan = {
        "goal": "Search and summarize a document",
        "tasks": [
            {
                "id": 1,
                "action": "search",
                "description": "Find the document",
                "parameters": {"query": "sales report"},
                "depends_on": []
            },
            {
                "id": 2,
                "action": "summarize",
                "description": "Summarize it",
                "parameters": {"text": "document content here"},
                "depends_on": [1]
            }
        ]
    }
    
    is_valid, errors = validate_plan(valid_plan)
    print_validation_result(is_valid, errors)
    
    # --------------------------------------------------
    # TEST 2: Invalid action
    # --------------------------------------------------
    print("TEST 2: Invalid Action (hack_system)")
    print("-" * 40)
    
    invalid_action_plan = {
        "goal": "Do something bad",
        "tasks": [
            {
                "id": 1,
                "action": "hack_system",  # NOT ALLOWED!
                "description": "Hack the system",
                "parameters": {"target": "database"}
            }
        ]
    }
    
    is_valid, errors = validate_plan(invalid_action_plan)
    print_validation_result(is_valid, errors)
    
    # --------------------------------------------------
    # TEST 3: Missing parameters
    # --------------------------------------------------
    print("TEST 3: Missing Required Parameter")
    print("-" * 40)
    
    missing_param_plan = {
        "goal": "Search for something",
        "tasks": [
            {
                "id": 1,
                "action": "search",
                "description": "Search",
                "parameters": {}  # Missing 'query'!
            }
        ]
    }
    
    is_valid, errors = validate_plan(missing_param_plan)
    print_validation_result(is_valid, errors)
    
    # --------------------------------------------------
    # TEST 4: Invalid dependency
    # --------------------------------------------------
    print("TEST 4: Invalid Dependency")
    print("-" * 40)
    
    bad_dependency_plan = {
        "goal": "Test dependencies",
        "tasks": [
            {
                "id": 1,
                "action": "search",
                "description": "Search",
                "parameters": {"query": "test"},
                "depends_on": [99]  # Task 99 doesn't exist!
            }
        ]
    }
    
    is_valid, errors = validate_plan(bad_dependency_plan)
    print_validation_result(is_valid, errors)
    
    print("=" * 60)
    print("VALIDATOR TESTS COMPLETE")
    print("=" * 60)
