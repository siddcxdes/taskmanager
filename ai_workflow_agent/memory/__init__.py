# memory/__init__.py
"""
Memory module for the AI Workflow Agent.

Provides short-term (session) and long-term (persistent) memory
to help the agent maintain context across interactions.
"""

from memory.base import MemoryEntry, Message
from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from memory.manager import MemoryManager

__all__ = [
    'MemoryEntry',
    'Message',
    'ShortTermMemory',
    'LongTermMemory',
    'MemoryManager',
]
