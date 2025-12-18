# memory/base.py
"""
Base classes for the memory system.

These define the data structures used to store memories:
- Message: A single message in a conversation
- MemoryEntry: A piece of information stored in long-term memory
"""

from datetime import datetime


class Message:
    """
    Represents a single message in a conversation.
    
    Used by short-term memory to track conversation history.
    
    Attributes:
        role: Who sent the message ("user", "assistant", "system")
        content: The message text
        timestamp: When the message was sent
        metadata: Optional extra information
    """
    
    # Valid roles for messages
    VALID_ROLES = ["user", "assistant", "system"]
    
    def __init__(self, role, content, metadata=None):
        """
        Create a message.
        
        Args:
            role: "user", "assistant", or "system"
            content: The message text
            metadata: Optional dict of extra info
        """
        if role not in self.VALID_ROLES:
            raise ValueError(f"Invalid role '{role}'. Must be one of {self.VALID_ROLES}")
        
        self.role = role
        self.content = content
        self.timestamp = datetime.now().isoformat()
        self.metadata = metadata or {}
    
    def to_dict(self):
        """Convert to dictionary (for JSON serialization)."""
        return {
            "role": self.role,
            "content": self.content,
            "timestamp": self.timestamp,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create a Message from a dictionary."""
        msg = cls(
            role=data["role"],
            content=data["content"],
            metadata=data.get("metadata", {})
        )
        msg.timestamp = data.get("timestamp", msg.timestamp)
        return msg
    
    def __repr__(self):
        preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"Message({self.role}: {preview!r})"


class MemoryEntry:
    """
    Represents a piece of information in long-term memory.
    
    Used to store facts, preferences, or summaries that should
    persist across sessions.
    
    Attributes:
        key: Unique identifier for this memory
        value: The actual content/information
        category: Type of memory ("fact", "preference", "summary", etc.)
        importance: How important this memory is (1-10)
        created_at: When this memory was created
        accessed_at: When this memory was last accessed
        access_count: How many times this memory was accessed
    """
    
    def __init__(self, key, value, category="general", importance=5):
        """
        Create a memory entry.
        
        Args:
            key: Unique identifier (e.g., "user_name", "last_topic")
            value: The content to store
            category: Category for organization
            importance: 1-10 scale (default 5)
        """
        self.key = key
        self.value = value
        self.category = category
        self.importance = max(1, min(10, importance))  # Clamp to 1-10
        self.created_at = datetime.now().isoformat()
        self.accessed_at = self.created_at
        self.access_count = 0
    
    def access(self):
        """Record that this memory was accessed."""
        self.accessed_at = datetime.now().isoformat()
        self.access_count += 1
    
    def to_dict(self):
        """Convert to dictionary (for JSON serialization)."""
        return {
            "key": self.key,
            "value": self.value,
            "category": self.category,
            "importance": self.importance,
            "created_at": self.created_at,
            "accessed_at": self.accessed_at,
            "access_count": self.access_count
        }
    
    @classmethod
    def from_dict(cls, data):
        """Create a MemoryEntry from a dictionary."""
        entry = cls(
            key=data["key"],
            value=data["value"],
            category=data.get("category", "general"),
            importance=data.get("importance", 5)
        )
        entry.created_at = data.get("created_at", entry.created_at)
        entry.accessed_at = data.get("accessed_at", entry.accessed_at)
        entry.access_count = data.get("access_count", 0)
        return entry
    
    def __repr__(self):
        preview = str(self.value)[:30] + "..." if len(str(self.value)) > 30 else str(self.value)
        return f"MemoryEntry({self.key}: {preview!r})"


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Memory Base Classes")
    print("=" * 60)
    
    # Test Message
    print("\n1. Testing Message...")
    
    msg = Message("user", "Hello, how are you?")
    print(f"   Created: {msg}")
    print(f"   As dict: {msg.to_dict()}")
    
    # Test roundtrip
    msg2 = Message.from_dict(msg.to_dict())
    print(f"   Roundtrip: {msg2}")
    
    # Test invalid role
    try:
        bad_msg = Message("invalid_role", "test")
    except ValueError as e:
        print(f"   ✓ Correctly rejected invalid role: {e}")
    
    # Test MemoryEntry
    print("\n2. Testing MemoryEntry...")
    
    entry = MemoryEntry(
        key="user_preference",
        value="User prefers JSON output format",
        category="preference",
        importance=7
    )
    print(f"   Created: {entry}")
    print(f"   As dict: {entry.to_dict()}")
    
    # Test access tracking
    entry.access()
    entry.access()
    print(f"   After 2 accesses: count={entry.access_count}")
    
    # Test roundtrip
    entry2 = MemoryEntry.from_dict(entry.to_dict())
    print(f"   Roundtrip: {entry2}")
    
    print("\n" + "=" * 60)
    print("✓ Memory Base Classes working correctly!")
    print("=" * 60)
