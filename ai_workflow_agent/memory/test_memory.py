# memory/test_memory.py
"""
Comprehensive test for the memory system.

Tests the complete memory functionality including
integration with the agent workflow.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory import MemoryManager


def test_conversation_flow():
    """
    Test a realistic conversation flow with memory.
    """
    print("=" * 60)
    print("TEST: Conversation Flow with Memory")
    print("=" * 60)
    
    # Create manager with test storage
    test_path = "data/test_conversation_memory.json"
    manager = MemoryManager(long_term_path=test_path)
    
    # Simulate a multi-turn conversation
    print("\n--- Turn 1: Introduction ---")
    manager.add_user_message("Hi, my name is Bob and I work at TechCorp")
    manager.remember("user_name", "Bob", category="user_info", importance=8)
    manager.remember("user_company", "TechCorp", category="user_info", importance=7)
    manager.add_assistant_message("Hello Bob! Welcome. How can I help you with TechCorp today?")
    
    print(f"Context after turn 1:")
    print(manager.get_full_context())
    
    print("\n--- Turn 2: Task Request ---")
    manager.add_user_message("I need to analyze our Q3 financials")
    manager.remember("current_task", "Q3 financial analysis", category="context", importance=6)
    manager.add_assistant_message("I'll help you analyze the Q3 financials. Let me search for relevant documents.")
    
    print("\n--- Turn 3: Important Information ---")
    manager.add_user_message("Our target is $2M revenue and 15% growth")
    manager.remember("revenue_target", "$2M", category="facts", importance=9)
    manager.remember("growth_target", "15%", category="facts", importance=9)
    manager.add_assistant_message("Got it - targeting $2M revenue and 15% growth. I'll compare against these targets.")
    
    # Check what we remember
    print("\n--- Memory Check ---")
    print(f"User name: {manager.recall('user_name')}")
    print(f"Company: {manager.recall('user_company')}")
    print(f"Revenue target: {manager.recall('revenue_target')}")
    print(f"Growth target: {manager.recall('growth_target')}")
    
    # Full context for LLM
    print("\n--- Full Context for Next LLM Call ---")
    print(manager.get_full_context())
    
    # Cleanup
    if os.path.exists(test_path):
        os.remove(test_path)
    
    return True


def test_persistence():
    """
    Test that long-term memory persists across restarts.
    """
    print("\n" + "=" * 60)
    print("TEST: Memory Persistence")
    print("=" * 60)
    
    test_path = "data/test_persistence_memory.json"
    
    # Session 1: Store important information
    print("\n--- Session 1: Store memories ---")
    manager1 = MemoryManager(long_term_path=test_path)
    manager1.remember("api_key_location", "~/.config/api_key", importance=10)
    manager1.remember("preferred_format", "JSON", importance=7)
    manager1.remember("timezone", "UTC-5", importance=5)
    manager1.add_user_message("Remember, I prefer JSON output")
    manager1.add_assistant_message("I'll remember that you prefer JSON output")
    
    print(f"Session 1 memories: {manager1.long_term.list_keys()}")
    print(f"Session 1 conversation: {len(manager1.short_term)} messages")
    
    # Simulate restart (delete manager1)
    del manager1
    
    # Session 2: Load and verify
    print("\n--- Session 2: After 'restart' ---")
    manager2 = MemoryManager(long_term_path=test_path)
    
    print(f"Session 2 memories: {manager2.long_term.list_keys()}")
    print(f"Session 2 conversation: {len(manager2.short_term)} messages (reset)")
    
    # Verify long-term memories survived
    assert manager2.recall("api_key_location") == "~/.config/api_key", "Long-term memory lost!"
    assert manager2.recall("preferred_format") == "JSON", "Long-term memory lost!"
    assert len(manager2.short_term) == 0, "Short-term should be empty after restart"
    
    print("\n✓ Long-term memory persisted correctly!")
    print("✓ Short-term memory correctly reset!")
    
    # Cleanup
    if os.path.exists(test_path):
        os.remove(test_path)
    
    return True


def test_context_building():
    """
    Test that context is built correctly for LLM prompts.
    """
    print("\n" + "=" * 60)
    print("TEST: Context Building for LLM")
    print("=" * 60)
    
    test_path = "data/test_context_memory.json"
    manager = MemoryManager(long_term_path=test_path)
    
    # Add various types of information
    manager.remember("user_role", "Data Analyst", category="user_info", importance=8)
    manager.remember("tool_preference", "Python", category="preferences", importance=6)
    
    manager.add_system_message("You are a helpful data analysis assistant.")
    manager.add_user_message("Can you help me with a regression analysis?")
    manager.add_assistant_message("Of course! What data would you like to analyze?")
    manager.add_user_message("I have sales data from 2020-2023")
    
    # Get context
    context = manager.get_full_context()
    
    print("\nGenerated context:")
    print("-" * 40)
    print(context)
    print("-" * 40)
    
    # Verify context contains important elements
    assert "Data Analyst" in context, "Should include user role"
    assert "regression analysis" in context, "Should include conversation"
    
    print("\n✓ Context correctly combines memories and conversation!")
    
    # Cleanup
    if os.path.exists(test_path):
        os.remove(test_path)
    
    return True


def test_memory_overflow():
    """
    Test that short-term memory correctly handles overflow.
    """
    print("\n" + "=" * 60)
    print("TEST: Memory Overflow Handling")
    print("=" * 60)
    
    # Create with very small limit
    test_path = "data/test_overflow_memory.json"
    manager = MemoryManager(short_term_max=3, long_term_path=test_path)
    
    # Add more messages than the limit
    manager.add_user_message("Message 1")
    manager.add_user_message("Message 2")
    manager.add_user_message("Message 3")
    manager.add_user_message("Message 4")
    manager.add_user_message("Message 5")
    
    messages = manager.get_conversation_history()
    
    print(f"Added 5 messages with limit of 3")
    print(f"Messages in memory: {len(messages)}")
    print(f"Content: {[m.content for m in messages]}")
    
    # Should only have last 3 messages
    assert len(messages) == 3, "Should only keep 3 messages"
    assert messages[0].content == "Message 3", "Should have dropped oldest"
    
    print("\n✓ Memory correctly handles overflow!")
    
    # Cleanup
    if os.path.exists(test_path):
        os.remove(test_path)
    
    return True


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("AI WORKFLOW AGENT - MEMORY SYSTEM TESTS")
    print("=" * 60)
    
    results = []
    
    results.append(("Conversation Flow", test_conversation_flow()))
    results.append(("Persistence", test_persistence()))
    results.append(("Context Building", test_context_building()))
    results.append(("Overflow Handling", test_memory_overflow()))
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + ("✅ All tests passed!" if all_passed else "❌ Some tests failed"))
    print("=" * 60)


if __name__ == "__main__":
    main()
