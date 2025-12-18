# executor/__init__.py
"""
Executor module for the AI Workflow Agent.

The Executor takes a validated plan and runs it step by step,
using tools to perform each action.
"""

from executor.executor import Executor, ExecutionResult, TaskResult

__all__ = [
    'Executor',
    'ExecutionResult',
    'TaskResult',
]
