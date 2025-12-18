"""
AI Workflow Automation Agent - RAG Agent

This module combines the Retriever and Planner into a complete RAG-enabled agent.

THE FLOW:
1. User provides a goal
2. Agent retrieves relevant context from documents
3. Agent creates a plan using goal + context
4. Plan is validated
5. Ready for execution

This is the "brain" of the system - it knows how to use documents
to create better, more informed plans.
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.retriever import Retriever, format_context
from planner import Planner
from validator import validate_plan, print_validation_result


# =============================================================================
# RAG AGENT CLASS
# =============================================================================

class RAGAgent:
    """
    An agent that uses RAG (Retrieval Augmented Generation) to create plans.
    
    Instead of planning blindly, it first searches relevant documents
    and uses that context to create more informed plans.
    
    Usage:
        agent = RAGAgent()
        agent.load_documents("data/documents")
        result = agent.process_goal("Summarize the Q4 revenue")
    """
    
    def __init__(self, 
                 embedder_provider="mock", 
                 planner_provider="mock",
                 planner_api_key=None):
        """
        Initialize the RAG Agent.
        
        Args:
            embedder_provider: Which embedder for retrieval ("mock", "openai")
            planner_provider: Which LLM for planning ("mock", "openai")
            planner_api_key: API key for the planner (if using OpenAI)
        """
        # Create retriever
        self.retriever = Retriever(embedder_provider=embedder_provider)
        
        # Create planner
        self.planner = Planner(
            provider=planner_provider,
            api_key=planner_api_key
        )
        
        self.is_ready = False
    
    def load_documents(self, folder_path, chunk_size=500):
        """
        Load and index documents from a folder.
        
        Args:
            folder_path: Path to folder containing documents
            chunk_size: Maximum characters per chunk
        
        Returns:
            Number of chunks indexed
        """
        count = self.retriever.index_folder(folder_path, chunk_size=chunk_size)
        self.is_ready = count > 0
        return count
    
    def load_vector_store(self, store_path):
        """
        Load a previously saved vector store.
        
        Args:
            store_path: Path to the vector store JSON file
        """
        success = self.retriever.load_store(store_path)
        self.is_ready = success
        return success
    
    def save_vector_store(self, store_path):
        """
        Save the current vector store for later use.
        
        Args:
            store_path: Path to save the store
        """
        self.retriever.save_store(store_path)
    
    def retrieve_context(self, query, top_k=3, max_length=2000):
        """
        Retrieve relevant context for a query.
        
        Args:
            query: The user's goal or question
            top_k: How many chunks to retrieve
            max_length: Maximum context length
        
        Returns:
            Formatted context string
        """
        if not self.is_ready:
            return "No documents loaded."
        
        return self.retriever.retrieve_as_context(
            query, 
            top_k=top_k, 
            max_context_length=max_length
        )
    
    def create_plan(self, goal, use_rag=True, top_k=3):
        """
        Create an execution plan for a goal.
        
        Args:
            goal: What the user wants to accomplish
            use_rag: Whether to retrieve context first (default True)
            top_k: How many chunks to retrieve for context
        
        Returns:
            Dictionary with plan, context, and validation results
        """
        print(f"🎯 Goal: {goal}")
        print()
        
        # Step 1: Retrieve context (if using RAG)
        context = None
        if use_rag and self.is_ready:
            print("📚 Retrieving relevant context...")
            context = self.retrieve_context(goal, top_k=top_k)
            print(f"   Found context ({len(context)} characters)")
            print()
        
        # Step 2: Create plan
        print("📝 Creating plan...")
        plan = self.planner.create_plan(goal, context=context)
        
        if plan is None:
            return {
                "success": False,
                "error": "Failed to create plan",
                "goal": goal,
                "context": context,
                "plan": None,
                "is_valid": False,
                "validation_errors": []
            }
        
        print()
        
        # Step 3: Validate plan
        print("✅ Validating plan...")
        is_valid, errors = validate_plan(plan)
        print_validation_result(is_valid, errors)
        
        return {
            "success": is_valid,
            "goal": goal,
            "context": context,
            "plan": plan,
            "is_valid": is_valid,
            "validation_errors": errors
        }
    
    def process_goal(self, goal, top_k=3):
        """
        Main entry point: Process a user's goal end-to-end.
        
        This is the method you'll use most often.
        
        Args:
            goal: What the user wants to accomplish
            top_k: How many document chunks to retrieve
        
        Returns:
            Result dictionary with plan and metadata
        """
        print("=" * 60)
        print("RAG AGENT - Processing Goal")
        print("=" * 60)
        print()
        
        result = self.create_plan(goal, use_rag=True, top_k=top_k)
        
        if result["success"]:
            print("✨ Plan created successfully!")
        else:
            print("❌ Plan creation failed")
            if result["validation_errors"]:
                print("   Errors:", result["validation_errors"])
        
        return result


# =============================================================================
# CONVENIENCE FUNCTION
# =============================================================================

def create_rag_agent(documents_folder=None, 
                     vector_store_path=None,
                     embedder="mock",
                     planner="mock",
                     planner_api_key=None):
    """
    Create a configured RAG agent.
    
    Args:
        documents_folder: Folder to index (or None to skip)
        vector_store_path: Path to load/save vector store
        embedder: Embedder provider
        planner: Planner provider
        planner_api_key: API key for planner
    
    Returns:
        Configured RAGAgent instance
    """
    agent = RAGAgent(
        embedder_provider=embedder,
        planner_provider=planner,
        planner_api_key=planner_api_key
    )
    
    # Try to load existing store
    if vector_store_path and os.path.exists(vector_store_path):
        agent.load_vector_store(vector_store_path)
    # Otherwise index documents
    elif documents_folder:
        agent.load_documents(documents_folder)
        if vector_store_path:
            agent.save_vector_store(vector_store_path)
    
    return agent


# =============================================================================
# TEST THE RAG AGENT
# =============================================================================

if __name__ == "__main__":
    import json
    
    print("=" * 60)
    print("RAG AGENT TEST")
    print("=" * 60)
    print()
    
    # Create agent
    agent = create_rag_agent(
        documents_folder="data/documents",
        vector_store_path="data/vector_store.json",
        embedder="mock",
        planner="mock"
    )
    
    print()
    print(f"Agent ready: {agent.is_ready}")
    print(f"Documents indexed: {agent.retriever.store.count()}")
    print()
    
    # Test goals
    test_goals = [
        "Summarize the quarterly sales report",
        "What was the revenue in Q4?",
        "Find and extract key challenges from the report",
    ]
    
    for goal in test_goals:
        print("\n" + "=" * 60)
        result = agent.process_goal(goal, top_k=2)
        
        if result["success"]:
            print("\n📋 Generated Plan:")
            print("-" * 40)
            print(json.dumps(result["plan"], indent=2))
        
        print()
        input("Press Enter to continue to next goal...")
    
    print("=" * 60)
    print("RAG AGENT TEST COMPLETE")
    print("=" * 60)
