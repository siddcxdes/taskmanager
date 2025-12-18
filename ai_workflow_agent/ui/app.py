"""
AI Workflow Agent - Streamlit App

This is the main entry point for the web UI.

Run with:
    cd ai_workflow_agent
    streamlit run ui/app.py

WHAT THIS APP DOES:
-------------------
1. Shows a chat interface
2. Takes user messages
3. Creates plans using the Planner
4. Executes plans using the Executor
5. Shows results to the user
6. Remembers conversation context

STREAMLIT BASICS:
-----------------
- The script runs top-to-bottom on every interaction
- Use st.session_state to persist data between reruns
- st.chat_message() creates chat bubbles
- st.chat_input() creates the input box at the bottom
"""

import os
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import streamlit as st

# Import our components
from ui.agent_interface import AgentInterface
from ui.components import (
    display_message,
    display_plan,
    display_result,
    display_status,
    display_error,
    display_welcome,
    create_sidebar_controls,
    create_sample_prompts
)


# =============================================================================
# PAGE CONFIG
# =============================================================================

st.set_page_config(
    page_title="AI Workflow Agent",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =============================================================================
# SESSION STATE INITIALIZATION
# =============================================================================

def init_session_state():
    """Initialize session state variables."""
    
    # Agent instance (persists across reruns)
    if "agent" not in st.session_state:
        st.session_state.agent = AgentInterface(
            use_mock=True,
            verbose=False
        )
    
    # Conversation messages for display
    if "messages" not in st.session_state:
        st.session_state.messages = []
    
    # Settings
    if "show_details" not in st.session_state:
        st.session_state.show_details = False
    
    if "auto_execute" not in st.session_state:
        st.session_state.auto_execute = True


# =============================================================================
# SIDEBAR
# =============================================================================

def render_sidebar():
    """Render the sidebar with controls and status."""
    
    st.sidebar.markdown("# 🤖 AI Agent")
    st.sidebar.markdown("---")
    
    # Get control values
    controls = create_sidebar_controls()
    
    # Update settings
    st.session_state.show_details = controls["show_details"]
    st.session_state.auto_execute = controls["auto_execute"]
    
    # Handle clear button
    if controls["clear_clicked"]:
        st.session_state.messages = []
        st.session_state.agent.clear_conversation()
        st.rerun()
    
    # Show status
    st.sidebar.markdown("---")
    status = st.session_state.agent.get_status()
    display_status(status)
    
    # Mode warning
    if controls["use_mock"]:
        st.sidebar.warning("📝 Mock mode - responses are simulated")
    
    return controls


# =============================================================================
# MAIN CHAT INTERFACE
# =============================================================================

def render_chat():
    """Render the main chat interface."""
    
    st.markdown("# 🤖 AI Workflow Agent")
    st.markdown("*Your intelligent assistant for workflow automation*")
    st.markdown("---")
    
    # Show welcome message if no conversation yet
    if not st.session_state.messages:
        display_welcome()
        
        # Show sample prompts
        selected = create_sample_prompts()
        if selected:
            process_message(selected)
            st.rerun()
    
    # Display conversation history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            
            # Show plan/result details if enabled
            if st.session_state.show_details:
                if "plan" in msg and msg["plan"]:
                    display_plan(msg["plan"])
                if "result" in msg and msg["result"]:
                    display_result(msg["result"])
    
    # Chat input
    if prompt := st.chat_input("What would you like me to do?"):
        process_message(prompt)
        st.rerun()


def process_message(user_message: str):
    """
    Process a user message and generate a response.
    
    Args:
        user_message: The user's input
    """
    # Add user message to display
    st.session_state.messages.append({
        "role": "user",
        "content": user_message
    })
    
    # Get response from agent
    with st.spinner("🤔 Thinking..."):
        response = st.session_state.agent.process_message(
            user_message,
            execute=st.session_state.auto_execute
        )
    
    # Add assistant response to display
    st.session_state.messages.append({
        "role": "assistant",
        "content": response.message,
        "plan": response.plan,
        "result": response.result,
        "success": response.success
    })
    
    # Show error if there was one
    if response.error and st.session_state.show_details:
        st.error(response.error)


# =============================================================================
# MAIN APP
# =============================================================================

def main():
    """Main app entry point."""
    
    # Initialize session state
    init_session_state()
    
    # Render sidebar
    render_sidebar()
    
    # Render main chat
    render_chat()


if __name__ == "__main__":
    main()
