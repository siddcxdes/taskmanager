# memory/manager.py
"""
Memory Manager - unified interface for all memory types.

The Memory Manager combines short-term and long-term memory
into a single, easy-to-use interface.

It handles:
- Adding messages to short-term memory
- Storing important facts in long-term memory
- Building context for LLM prompts
- Saving and loading persistent data
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory


class MemoryManager:
    """
    Unified interface for managing agent memory.
    
    Combines:
    - Short-term memory: Recent conversation history
    - Long-term memory: Persistent facts and preferences
    
    Usage:
        manager = MemoryManager()
        
        # Track conversation
        manager.add_user_message("What is 2 + 2?")
        manager.add_assistant_message("4")
        
        # Store persistent facts
        manager.remember("user_name", "Alice")
        
        # Get context for LLM
        context = manager.get_full_context()
    """
    
    def __init__(
        self,
        short_term_max=20,
        long_term_path="data/long_term_memory.json"
    ):
        """
        Create a memory manager.
        
        Args:
            short_term_max: Max messages in short-term memory
            long_term_path: Path for long-term memory storage
        """
        self.short_term = ShortTermMemory(max_messages=short_term_max)
        self.long_term = LongTermMemory(storage_path=long_term_path)
    
    # ========================================
    # Short-term memory operations
    # ========================================
    
    def add_user_message(self, content, metadata=None):
        """Add a user message to conversation history."""
        self.short_term.add_user_message(content, metadata)
    
    def add_assistant_message(self, content, metadata=None):
        """Add an assistant message to conversation history."""
        self.short_term.add_assistant_message(content, metadata)
    
    def add_system_message(self, content, metadata=None):
        """Add a system message to conversation history."""
        self.short_term.add_system_message(content, metadata)
    
    def add_execution_result(self, result):
        """Store an execution result."""
        self.short_term.add_execution_result(result)
    
    def get_conversation_history(self, n=None):
        """Get recent conversation messages."""
        return self.short_term.get_messages(n)
    
    def get_last_user_message(self):
        """Get the last user message."""
        return self.short_term.get_last_user_message()
    
    # ========================================
    # Long-term memory operations
    # ========================================
    
    def remember(self, key, value, category="general", importance=5):
        """
        Store something in long-term memory.
        
        Args:
            key: Unique identifier
            value: What to remember
            category: Category for organization
            importance: How important (1-10)
        """
        self.long_term.store(key, value, category, importance)
    
    def recall(self, key, default=None):
        """
        Recall something from long-term memory.
        
        Args:
            key: What to recall
            default: Value if not found
            
        Returns:
            The remembered value
        """
        return self.long_term.get(key, default)
    
    def forget(self, key):
        """Remove something from long-term memory."""
        return self.long_term.delete(key)
    
    def get_important_memories(self, min_importance=7):
        """Get all important memories."""
        return self.long_term.get_important(min_importance)
    
    # ========================================
    # Context building for LLM
    # ========================================
    
    def get_full_context(self, max_messages=10, max_memories=10):
        """
        Get combined context from all memory sources.
        
        This is the main method for building LLM context.
        
        Args:
            max_messages: Max conversation messages to include
            max_memories: Max long-term memories to include
            
        Returns:
            Formatted string with all relevant context
        """
        parts = []
        
        # Add long-term memories (persistent context)
        lt_context = self.long_term.get_context_for_llm(max_memories)
        if lt_context != "No stored memories.":
            parts.append(lt_context)
        
        # Add short-term conversation history
        st_context = self.short_term.get_context_for_llm(max_messages)
        if st_context != "No previous conversation.":
            parts.append(st_context)
        
        if not parts:
            return "No context available."
        
        return "\n\n".join(parts)
    
    # ========================================
    # Utility methods
    # ========================================
    
    def save(self):
        """Explicitly save long-term memory to disk."""
        self.long_term.save()
    
    def clear_conversation(self):
        """Clear short-term memory only."""
        self.short_term.clear()
    
    def clear_all(self):
        """Clear both short-term and long-term memory."""
        self.short_term.clear()
        self.long_term.clear()
    
    def get_stats(self):
        """Get statistics about memory usage."""
        return {
            "short_term": self.short_term.get_summary(),
            "long_term": self.long_term.get_stats()
        }
    
    def __repr__(self):
        return f"MemoryManager(short={len(self.short_term)}, long={len(self.long_term)})"


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Memory Manager")
    print("=" * 60)
    
    # Use a test file for long-term memory
    test_path = "data/test_memory_manager.json"
    
    # Create manager
    manager = MemoryManager(
        short_term_max=10,
        long_term_path=test_path
    )
    print(f"\n1. Created: {manager}")
    
    # Simulate a conversation
    print("\n2. Simulating a conversation...")
    
    manager.add_user_message("Hi, I'm Alice!")
    manager.remember("user_name", "Alice", category="user_info", importance=8)
    manager.add_assistant_message("Hello Alice! How can I help you today?")
    
    manager.add_user_message("I want to analyze our Q4 sales report.")
    manager.remember("current_task", "Q4 sales analysis", category="context", importance=6)
    manager.add_assistant_message("I'll help you analyze the Q4 sales report. Let me search for it.")
    
    manager.add_user_message("The budget is $50,000")
    manager.remember("budget", "$50,000", category="facts", importance=9)
    manager.add_assistant_message("Got it, I'll keep the $50,000 budget in mind.")
    
    print(f"   Manager now: {manager}")
    
    # Get full context
    print("\n3. Full context for LLM:")
    print("-" * 40)
    context = manager.get_full_context()
    print(context)
    print("-" * 40)
    
    # Recall memories
    print("\n4. Recalling memories...")
    print(f"   User name: {manager.recall('user_name')}")
    print(f"   Budget: {manager.recall('budget')}")
    print(f"   Unknown: {manager.recall('unknown', 'not found')}")
    
    # Get stats
    print("\n5. Memory stats:")
    stats = manager.get_stats()
    print(f"   Short-term: {stats['short_term']}")
    print(f"   Long-term: {stats['long_term']}")
    
    # Test persistence
    print("\n6. Testing persistence...")
    manager.save()
    
    # Create new manager (simulating restart)
    manager2 = MemoryManager(long_term_path=test_path)
    print(f"   After restart: {manager2}")
    print(f"   User name still: {manager2.recall('user_name')}")
    print(f"   Conversation history: {len(manager2.short_term)} (lost, as expected)")
    
    # Cleanup
    print("\n7. Cleaning up...")
    if os.path.exists(test_path):
        os.remove(test_path)
        print(f"   Removed {test_path}")
    
    print("\n" + "=" * 60)
    print("✓ Memory Manager working correctly!")
    print("=" * 60)
