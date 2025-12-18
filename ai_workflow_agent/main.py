"""
AI Workflow Automation Agent - Main Entry Point

This is where everything starts.
Right now it just prints information about the project.
We'll add more functionality in each step.
"""

# Import our configuration
from config import PROJECT_NAME, VERSION, ALLOWED_ACTIONS, ACTION_DESCRIPTIONS

# Import schema and validator (Step 2)
from schema import EXAMPLE_PLAN, print_schema_summary
from validator import validate_plan, print_validation_result

# Import planner (Step 3)
from planner import Planner


def print_welcome():
    """
    Print a welcome message.
    This helps us verify the setup is working.
    """
    print("=" * 60)
    print(f"  {PROJECT_NAME}")
    print(f"  Version: {VERSION}")
    print("=" * 60)
    print()


def print_allowed_actions():
    """
    Print all actions the agent can perform.
    This is useful for understanding what's possible.
    """
    print("ALLOWED ACTIONS:")
    print("-" * 40)
    
    for action in ALLOWED_ACTIONS:
        description = ACTION_DESCRIPTIONS.get(action, "No description")
        print(f"  • {action}: {description}")
    
    print()


def print_architecture():
    """
    Print the architecture diagram.
    This reminds us how the system works.
    """
    print("ARCHITECTURE:")
    print("-" * 40)
    print("""
    USER GOAL
        ↓
    ┌─────────┐    ┌───────────┐    ┌──────────┐
    │ PLANNER │ →  │ VALIDATOR │ →  │ EXECUTOR │
    │  (LLM)  │    │  (Code)   │    │  (Code)  │
    └─────────┘    └───────────┘    └──────────┘
        ↑                               ↓
        └──────── MEMORY ←──────────────┘
    """)
    print()


def main():
    """
    Main function - the starting point of our program.
    """
    import json
    
    print_welcome()
    print_allowed_actions()
    print_architecture()
    
    # Step 2: Demonstrate validation
    print("=" * 60)
    print("STEP 2: JSON CONTRACT & VALIDATION")
    print("=" * 60)
    print()
    
    print("Validating example plan...")
    is_valid, errors = validate_plan(EXAMPLE_PLAN)
    print_validation_result(is_valid, errors)
    
    # Step 3: Demonstrate planner
    print("=" * 60)
    print("STEP 3: PLANNER (Goal → Plan)")
    print("=" * 60)
    print()
    
    # Create a planner with mock provider (no API key needed)
    planner = Planner(provider="mock")
    
    # Example goal
    user_goal = "Read the quarterly report and summarize the key points"
    print(f"User Goal: \"{user_goal}\"")
    print()
    
    # Generate a plan
    plan = planner.create_plan(user_goal)
    
    if plan:
        print()
        print("Generated Plan:")
        print(json.dumps(plan, indent=2))
        print()
        
        # Validate the generated plan
        print("Validating generated plan...")
        is_valid, errors = validate_plan(plan)
        print_validation_result(is_valid, errors)
    
    print("STATUS: Step 3 Complete - Planner Built")
    print()
    print("Next steps:")
    print("  Step 4: Document ingestion (PDF, text)")
    print("  Step 5: Embeddings")
    print("  Step 6: RAG (retrieval)")
    print("  ... and more!")
    print()


# This is Python's way of saying "run main() when this file is executed directly"
if __name__ == "__main__":
    main()
