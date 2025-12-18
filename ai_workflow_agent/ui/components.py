"""
UI Components
Reusable Streamlit components for the agent interface.

This module provides:
- Message display (user/assistant bubbles)
- Plan visualization
- Execution result display
- Status indicators

WHY SEPARATE COMPONENTS?
------------------------
Keeps the main app.py clean and focused on flow.
Components can be reused and tested independently.
"""

import streamlit as st
from typing import Dict, List, Any, Optional


def display_message(role: str, content: str, timestamp: str = None):
    """
    Display a chat message.
    
    Args:
        role: "user" or "assistant"
        content: The message text
        timestamp: Optional timestamp to display
    """
    if role == "user":
        with st.chat_message("user"):
            st.write(content)
    else:
        with st.chat_message("assistant"):
            st.write(content)


def display_plan(plan: Dict):
    """
    Display an execution plan in a nice format.
    
    Args:
        plan: The plan dictionary
    """
    if not plan:
        return
    
    with st.expander("📋 View Plan", expanded=False):
        st.markdown(f"**Name:** {plan.get('name', 'Unnamed')}")
        st.markdown(f"**Goal:** {plan.get('goal', 'No goal specified')}")
        
        tasks = plan.get("tasks", [])
        if tasks:
            st.markdown("**Tasks:**")
            for i, task in enumerate(tasks, 1):
                action = task.get("action", "unknown")
                desc = task.get("description", "")
                st.markdown(f"{i}. `{action}` - {desc}")


def display_result(result: Dict):
    """
    Display an execution result.
    
    Args:
        result: The result dictionary from executor
    """
    if not result:
        return
    
    success = result.get("success", False)
    total = result.get("total_tasks", 0)
    succeeded = result.get("successful_tasks", 0)
    failed = result.get("failed_tasks", 0)
    
    with st.expander("📊 Execution Details", expanded=False):
        # Status indicator
        if success:
            st.success(f"✅ All {total} tasks completed successfully")
        else:
            st.error(f"❌ {failed} of {total} tasks failed")
        
        # Task results
        task_results = result.get("task_results", [])
        if task_results:
            st.markdown("**Task Results:**")
            for tr in task_results:
                task_id = tr.get("task_id", "?")
                action = tr.get("action", "?")
                task_success = tr.get("success", False)
                output = tr.get("output", "")
                error = tr.get("error", "")
                
                if task_success:
                    st.markdown(f"✓ **{task_id}** (`{action}`): {output}")
                else:
                    st.markdown(f"✗ **{task_id}** (`{action}`): ❌ {error}")


def display_status(status: Dict):
    """
    Display agent status in the sidebar.
    
    Args:
        status: Status dictionary from agent
    """
    st.sidebar.markdown("### 📊 Status")
    
    mode = status.get("mode", "unknown")
    if mode == "mock":
        st.sidebar.info("🔧 Mock Mode (no API)")
    else:
        st.sidebar.success("🌐 Live Mode (OpenAI)")
    
    st.sidebar.metric("Conversation Length", status.get("conversation_length", 0))
    st.sidebar.metric("Memory Entries", status.get("memory_entries", 0))


def display_conversation(history: List[Dict]):
    """
    Display the full conversation history.
    
    Args:
        history: List of message dictionaries
    """
    for msg in history:
        display_message(
            role=msg.get("role", "user"),
            content=msg.get("content", ""),
            timestamp=msg.get("timestamp")
        )


def display_error(error: str):
    """Display an error message."""
    st.error(f"⚠️ {error}")


def display_thinking():
    """Display a thinking/loading indicator."""
    with st.spinner("🤔 Thinking..."):
        pass


def create_sidebar_controls():
    """
    Create sidebar controls and return their values.
    
    Returns:
        Dict with control values
    """
    st.sidebar.markdown("## ⚙️ Settings")
    
    # Mode selection
    use_mock = st.sidebar.checkbox(
        "Use Mock Mode",
        value=True,
        help="Mock mode doesn't require an API key"
    )
    
    # Execute plans
    auto_execute = st.sidebar.checkbox(
        "Auto-execute plans",
        value=True,
        help="Automatically execute plans when created"
    )
    
    # Show details
    show_details = st.sidebar.checkbox(
        "Show execution details",
        value=False,
        help="Show detailed plan and execution info"
    )
    
    st.sidebar.markdown("---")
    
    # Clear button
    clear_clicked = st.sidebar.button(
        "🗑️ Clear Conversation",
        use_container_width=True
    )
    
    return {
        "use_mock": use_mock,
        "auto_execute": auto_execute,
        "show_details": show_details,
        "clear_clicked": clear_clicked
    }


def create_sample_prompts():
    """
    Display sample prompts the user can click.
    
    Returns:
        Selected prompt or None
    """
    st.markdown("### 💡 Try these examples:")
    
    examples = [
        "Calculate 15 * 7 + 23",
        "List files in the current directory",
        "Search the web for Python tutorials",
        "Read the config file",
    ]
    
    cols = st.columns(2)
    selected = None
    
    for i, example in enumerate(examples):
        with cols[i % 2]:
            if st.button(example, key=f"example_{i}", use_container_width=True):
                selected = example
    
    return selected


def display_welcome():
    """Display the welcome message."""
    st.markdown("""
    ## 👋 Welcome to the AI Workflow Agent!
    
    I can help you:
    - 🧮 **Calculate** - Math expressions
    - 📁 **File Operations** - Read, write, list files
    - 🔍 **Search** - Search the web (mock)
    - 📧 **Email** - Send emails (mock)
    
    Type a message below or try one of the examples!
    """)


def format_output(output: Any) -> str:
    """
    Format output for display.
    
    Args:
        output: Any output value
        
    Returns:
        Formatted string
    """
    if output is None:
        return ""
    
    if isinstance(output, dict):
        return "\n".join(f"**{k}:** {v}" for k, v in output.items())
    
    if isinstance(output, list):
        return "\n".join(f"• {item}" for item in output)
    
    return str(output)
