# memory/short_term.py
"""
Short-term memory for conversation history.

Short-term memory stores:
- Recent messages in the conversation
- Context from the current session
- Execution results from recent tasks

It is lost when the program restarts (RAM only).
"""

import os
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.base import Message


class ShortTermMemory:
    """
    Stores recent conversation history.
    
    Uses a fixed-size buffer (deque) to keep only the N most recent
    messages. Older messages are automatically removed.
    
    Why limit size?
    - LLMs have token limits
    - Older context becomes less relevant
    - Keeps responses focused
    
    Usage:
        memory = ShortTermMemory(max_messages=10)
        
        memory.add_user_message("What is 2 + 2?")
        memory.add_assistant_message("2 + 2 = 4")
        
        context = memory.get_context_for_llm()
        # Returns formatted conversation for LLM prompt
    """
    
    def __init__(self, max_messages=20):
        """
        Create short-term memory.
        
        Args:
            max_messages: Maximum number of messages to remember
        """
        self.max_messages = max_messages
        self._messages = deque(maxlen=max_messages)
        self._execution_results = []  # Recent task execution results
    
    def add_message(self, role, content, metadata=None):
        """
        Add a message to memory.
        
        Args:
            role: "user", "assistant", or "system"
            content: The message text
            metadata: Optional extra info
        """
        msg = Message(role, content, metadata)
        self._messages.append(msg)
    
    def add_user_message(self, content, metadata=None):
        """Shorthand for adding a user message."""
        self.add_message("user", content, metadata)
    
    def add_assistant_message(self, content, metadata=None):
        """Shorthand for adding an assistant message."""
        self.add_message("assistant", content, metadata)
    
    def add_system_message(self, content, metadata=None):
        """Shorthand for adding a system message."""
        self.add_message("system", content, metadata)
    
    def add_execution_result(self, result):
        """
        Store an execution result from the Executor.
        
        Args:
            result: ExecutionResult or dict with execution info
        """
        # Convert to dict if needed
        if hasattr(result, 'to_dict'):
            result = result.to_dict()
        self._execution_results.append(result)
        
        # Keep only last 5 execution results
        if len(self._execution_results) > 5:
            self._execution_results.pop(0)
    
    def get_messages(self, n=None):
        """
        Get recent messages.
        
        Args:
            n: Number of messages to get (None = all)
            
        Returns:
            List of Message objects
        """
        if n is None:
            return list(self._messages)
        return list(self._messages)[-n:]
    
    def get_last_user_message(self):
        """Get the most recent user message, or None."""
        for msg in reversed(self._messages):
            if msg.role == "user":
                return msg
        return None
    
    def get_last_assistant_message(self):
        """Get the most recent assistant message, or None."""
        for msg in reversed(self._messages):
            if msg.role == "assistant":
                return msg
        return None
    
    def get_context_for_llm(self, max_messages=10):
        """
        Format conversation history for LLM prompt.
        
        Returns a string with the recent conversation formatted
        for inclusion in an LLM prompt.
        
        Args:
            max_messages: Maximum messages to include
            
        Returns:
            Formatted string of conversation history
        """
        messages = self.get_messages(max_messages)
        
        if not messages:
            return "No previous conversation."
        
        lines = ["Previous conversation:"]
        for msg in messages:
            role_label = msg.role.capitalize()
            lines.append(f"{role_label}: {msg.content}")
        
        return "\n".join(lines)
    
    def get_summary(self):
        """
        Get a brief summary of the current session.
        
        Returns:
            Dict with session statistics
        """
        user_count = sum(1 for m in self._messages if m.role == "user")
        assistant_count = sum(1 for m in self._messages if m.role == "assistant")
        
        return {
            "total_messages": len(self._messages),
            "user_messages": user_count,
            "assistant_messages": assistant_count,
            "execution_results": len(self._execution_results),
            "max_capacity": self.max_messages,
            "capacity_used": f"{len(self._messages)}/{self.max_messages}"
        }
    
    def clear(self):
        """Clear all messages from memory."""
        self._messages.clear()
        self._execution_results.clear()
    
    def __len__(self):
        """Number of messages in memory."""
        return len(self._messages)
    
    def __repr__(self):
        return f"ShortTermMemory({len(self)}/{self.max_messages} messages)"


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Short-term Memory")
    print("=" * 60)
    
    # Create memory
    memory = ShortTermMemory(max_messages=5)
    print(f"\n1. Created: {memory}")
    
    # Add some messages
    print("\n2. Adding messages...")
    memory.add_user_message("Hello!")
    memory.add_assistant_message("Hi! How can I help you?")
    memory.add_user_message("What is 2 + 2?")
    memory.add_assistant_message("2 + 2 equals 4.")
    
    print(f"   Memory now: {memory}")
    print(f"   Summary: {memory.get_summary()}")
    
    # Get context for LLM
    print("\n3. Context for LLM:")
    context = memory.get_context_for_llm()
    print(context)
    
    # Test max capacity
    print("\n4. Testing max capacity (adding more messages)...")
    memory.add_user_message("Message 5")
    memory.add_user_message("Message 6")
    memory.add_user_message("Message 7")
    
    print(f"   After adding 3 more: {memory}")
    print(f"   Messages: {[m.content for m in memory.get_messages()]}")
    # Should have dropped oldest messages
    
    # Test getting specific messages
    print("\n5. Getting specific messages...")
    print(f"   Last user message: {memory.get_last_user_message()}")
    print(f"   Last assistant message: {memory.get_last_assistant_message()}")
    
    # Test clear
    print("\n6. Clearing memory...")
    memory.clear()
    print(f"   After clear: {memory}")
    
    print("\n" + "=" * 60)
    print("✓ Short-term Memory working correctly!")
    print("=" * 60)
