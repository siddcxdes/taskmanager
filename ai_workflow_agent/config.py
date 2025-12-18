"""
AI Workflow Automation Agent - Configuration

This file contains all settings for the agent.
We keep configuration separate so it's easy to change later.
"""

# =============================================================================
# STEP 1: Basic Configuration
# =============================================================================

# Project name (just for display)
PROJECT_NAME = "AI Workflow Automation Agent"

# Version (we'll increment this as we build)
VERSION = "0.1.0"

# =============================================================================
# What actions are allowed?
# =============================================================================
# These are the ONLY actions the agent can perform.
# This is a security feature - the agent cannot do anything outside this list.
# Each action must have a matching Tool in the tools/ directory.

ALLOWED_ACTIONS = [
    # File operations
    "read_file",    # Read a file's contents
    "write_file",   # Write content to a file
    "list_files",   # List files in a directory
    
    # Computation
    "calculate",    # Perform mathematical calculations
    
    # Web/API operations (mock implementations)
    "search_web",   # Search the web for information
    "send_email",   # Send an email
    "call_api",     # Make an API call
    
    # Text operations (to be implemented)
    "summarize",    # Summarize text
    "extract",      # Extract specific information
    "answer",       # Provide a final answer
]

# =============================================================================
# Explanation of each action
# =============================================================================
ACTION_DESCRIPTIONS = {
    # File operations
    "read_file": "Read the contents of a file from disk",
    "write_file": "Write content to a file on disk",
    "list_files": "List all files in a directory",
    
    # Computation
    "calculate": "Safely evaluate a mathematical expression",
    
    # Web/API operations
    "search_web": "Search the web for information (mock)",
    "send_email": "Send an email (mock implementation)",
    "call_api": "Make an HTTP API call (mock)",
    
    # Text operations
    "summarize": "Create a summary of given text",
    "extract": "Extract specific pieces of information from text",
    "answer": "Provide the final answer to the user",
}

# =============================================================================
# Future settings (we'll add these in later steps)
# =============================================================================

# LLM settings (Step 3)
# LLM_MODEL = "gpt-3.5-turbo"
# LLM_API_KEY = "your-key-here"

# Embedding settings (Step 5)
# EMBEDDING_MODEL = "text-embedding-ada-002"
# VECTOR_DB_PATH = "./data/vectors"

# Memory settings (Step 9)
# SHORT_TERM_MEMORY_SIZE = 10  # Number of recent interactions to remember
# LONG_TERM_MEMORY_PATH = "./data/long_term_memory"
