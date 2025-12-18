"""
Non-interactive test for the RAG Agent
"""

import os
import sys
import json

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.rag_agent import create_rag_agent


def test_rag_agent():
    """Run non-interactive tests on the RAG agent."""
    
    print("=" * 60)
    print("RAG AGENT - NON-INTERACTIVE TEST")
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
    
    # Test a single goal
    goal = "Summarize the quarterly sales report and extract key revenue figures"
    
    print("=" * 60)
    result = agent.process_goal(goal, top_k=2)
    
    print()
    print("=" * 60)
    print("RESULT SUMMARY")
    print("=" * 60)
    print()
    print(f"Success: {result['success']}")
    print(f"Goal: {result['goal']}")
    print()
    
    if result["context"]:
        print("Context retrieved (first 300 chars):")
        print("-" * 40)
        print(result["context"][:300] + "...")
        print()
    
    if result["plan"]:
        print("Generated Plan:")
        print("-" * 40)
        print(json.dumps(result["plan"], indent=2))
    
    print()
    print("=" * 60)
    print("RAG AGENT TEST COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    test_rag_agent()
