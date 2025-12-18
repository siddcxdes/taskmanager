# memory/long_term.py
"""
Long-term memory for persistent storage.

Long-term memory stores:
- User preferences
- Important facts learned during conversations
- Summaries of past sessions
- Any information that should persist across restarts

Data is saved to a JSON file and loaded on startup.
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.base import MemoryEntry


class LongTermMemory:
    """
    Persistent memory that survives program restarts.
    
    Stores MemoryEntry objects organized by category.
    Automatically saves to disk when modified.
    
    Usage:
        memory = LongTermMemory("data/long_term_memory.json")
        
        # Store a fact
        memory.store("user_name", "Alice", category="user_info")
        
        # Retrieve it later (even after restart)
        name = memory.get("user_name")
        print(f"Hello, {name}!")
    """
    
    def __init__(self, storage_path="data/long_term_memory.json", auto_save=True):
        """
        Create long-term memory.
        
        Args:
            storage_path: Path to JSON file for persistence
            auto_save: Whether to save automatically on every change
        """
        self.storage_path = storage_path
        self.auto_save = auto_save
        self._entries = {}  # key -> MemoryEntry
        
        # Load existing memories if file exists
        if os.path.exists(storage_path):
            self.load()
    
    def store(self, key, value, category="general", importance=5):
        """
        Store a memory.
        
        Args:
            key: Unique identifier for this memory
            value: The content to store
            category: Category for organization
            importance: 1-10 scale
        """
        entry = MemoryEntry(key, value, category, importance)
        self._entries[key] = entry
        
        if self.auto_save:
            self.save()
    
    def get(self, key, default=None):
        """
        Retrieve a memory by key.
        
        Args:
            key: The memory key to look up
            default: Value to return if not found
            
        Returns:
            The stored value, or default if not found
        """
        entry = self._entries.get(key)
        if entry:
            entry.access()  # Track access
            return entry.value
        return default
    
    def get_entry(self, key):
        """Get the full MemoryEntry object (with metadata)."""
        entry = self._entries.get(key)
        if entry:
            entry.access()
        return entry
    
    def has(self, key):
        """Check if a memory exists."""
        return key in self._entries
    
    def delete(self, key):
        """Delete a memory."""
        if key in self._entries:
            del self._entries[key]
            if self.auto_save:
                self.save()
            return True
        return False
    
    def get_by_category(self, category):
        """
        Get all memories in a category.
        
        Args:
            category: The category to filter by
            
        Returns:
            List of MemoryEntry objects
        """
        return [
            entry for entry in self._entries.values()
            if entry.category == category
        ]
    
    def get_important(self, min_importance=7):
        """
        Get all memories above a certain importance level.
        
        Args:
            min_importance: Minimum importance (1-10)
            
        Returns:
            List of MemoryEntry objects
        """
        return [
            entry for entry in self._entries.values()
            if entry.importance >= min_importance
        ]
    
    def get_context_for_llm(self, max_entries=10):
        """
        Format important memories for LLM prompt.
        
        Returns:
            String with formatted memory context
        """
        # Get most important memories
        entries = sorted(
            self._entries.values(),
            key=lambda e: (e.importance, e.access_count),
            reverse=True
        )[:max_entries]
        
        if not entries:
            return "No stored memories."
        
        lines = ["Remembered information:"]
        for entry in entries:
            lines.append(f"- {entry.key}: {entry.value}")
        
        return "\n".join(lines)
    
    def save(self):
        """Save all memories to disk."""
        # Create directory if needed
        directory = os.path.dirname(self.storage_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)
        
        # Convert to JSON-serializable format
        data = {
            "version": "1.0",
            "saved_at": datetime.now().isoformat(),
            "entries": {
                key: entry.to_dict()
                for key, entry in self._entries.items()
            }
        }
        
        with open(self.storage_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    def load(self):
        """Load memories from disk."""
        try:
            with open(self.storage_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            entries_data = data.get("entries", {})
            self._entries = {
                key: MemoryEntry.from_dict(entry_data)
                for key, entry_data in entries_data.items()
            }
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Warning: Could not load memory file: {e}")
            self._entries = {}
    
    def list_keys(self):
        """Get all memory keys."""
        return list(self._entries.keys())
    
    def list_categories(self):
        """Get all unique categories."""
        return list(set(entry.category for entry in self._entries.values()))
    
    def get_stats(self):
        """Get memory statistics."""
        if not self._entries:
            return {"total": 0}
        
        categories = {}
        for entry in self._entries.values():
            categories[entry.category] = categories.get(entry.category, 0) + 1
        
        return {
            "total": len(self._entries),
            "categories": categories,
            "avg_importance": sum(e.importance for e in self._entries.values()) / len(self._entries),
            "storage_path": self.storage_path
        }
    
    def clear(self):
        """Clear all memories (also from disk)."""
        self._entries = {}
        if self.auto_save:
            self.save()
    
    def __len__(self):
        return len(self._entries)
    
    def __repr__(self):
        return f"LongTermMemory({len(self)} entries)"


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Long-term Memory")
    print("=" * 60)
    
    # Use a test file
    test_path = "data/test_long_term_memory.json"
    
    # Create memory
    memory = LongTermMemory(test_path)
    print(f"\n1. Created: {memory}")
    
    # Store some memories
    print("\n2. Storing memories...")
    memory.store("user_name", "Alice", category="user_info", importance=8)
    memory.store("preferred_format", "JSON", category="preferences", importance=7)
    memory.store("last_topic", "quarterly sales", category="context", importance=5)
    memory.store("important_fact", "Budget is $10,000", category="facts", importance=9)
    
    print(f"   Memory now: {memory}")
    print(f"   Stats: {memory.get_stats()}")
    
    # Retrieve memories
    print("\n3. Retrieving memories...")
    print(f"   user_name: {memory.get('user_name')}")
    print(f"   unknown_key: {memory.get('unknown_key', 'not found')}")
    
    # Get by category
    print("\n4. Getting by category...")
    user_info = memory.get_by_category("user_info")
    print(f"   user_info entries: {user_info}")
    
    # Get important memories
    print("\n5. Getting important memories (>= 7)...")
    important = memory.get_important(min_importance=7)
    print(f"   Important: {[e.key for e in important]}")
    
    # Get context for LLM
    print("\n6. Context for LLM:")
    context = memory.get_context_for_llm()
    print(context)
    
    # Test persistence
    print("\n7. Testing persistence...")
    print(f"   Saved to: {test_path}")
    
    # Create new instance (simulating restart)
    memory2 = LongTermMemory(test_path)
    print(f"   Loaded: {memory2}")
    print(f"   user_name from loaded: {memory2.get('user_name')}")
    
    # Cleanup
    print("\n8. Cleaning up test file...")
    if os.path.exists(test_path):
        os.remove(test_path)
        print(f"   Removed {test_path}")
    
    print("\n" + "=" * 60)
    print("✓ Long-term Memory working correctly!")
    print("=" * 60)
