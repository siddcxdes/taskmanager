"""
AI Workflow Automation Agent - Complete RAG Pipeline Test

This script tests the complete flow:
1. Load documents
2. Chunk them
3. Create embeddings
4. Store in vector store
5. Search and retrieve

This is the foundation for the RAG (Retrieval Augmented Generation) system.
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.ingest import ingest_folder
from rag.embeddings import create_embedder
from rag.vector_store import SimpleVectorStore, print_search_results


def run_rag_pipeline():
    """
    Run the complete RAG pipeline on our sample documents.
    """
    print("=" * 60)
    print("RAG PIPELINE - COMPLETE TEST")
    print("=" * 60)
    print()
    
    # =========================================================================
    # STEP 1: INGEST DOCUMENTS
    # =========================================================================
    print("STEP 1: Ingesting documents...")
    print("-" * 40)
    
    chunks = ingest_folder("data/documents", chunk_size=500)
    
    if not chunks:
        print("❌ No chunks created")
        return
    
    print()
    
    # =========================================================================
    # STEP 2: CREATE EMBEDDER
    # =========================================================================
    print("STEP 2: Creating embedder...")
    print("-" * 40)
    
    embedder = create_embedder("mock")  # Use "openai" for real embeddings
    print(f"   Embedder: {embedder.name}")
    print(f"   Dimension: {embedder.dimension}")
    print()
    
    # =========================================================================
    # STEP 3: CREATE VECTOR STORE & ADD CHUNKS
    # =========================================================================
    print("STEP 3: Creating vector store and adding chunks...")
    print("-" * 40)
    
    store = SimpleVectorStore()
    ids = store.add_chunks(chunks, embedder)
    
    print(f"   Added {len(ids)} chunks to vector store")
    print()
    
    # =========================================================================
    # STEP 4: SAVE VECTOR STORE
    # =========================================================================
    print("STEP 4: Saving vector store...")
    print("-" * 40)
    
    store.save("data/vector_store.json")
    print()
    
    # =========================================================================
    # STEP 5: TEST SEARCH
    # =========================================================================
    print("STEP 5: Testing search...")
    print("-" * 40)
    print()
    
    test_queries = [
        "What were the sales numbers?",
        "Tell me about revenue",
        "What are the challenges?",
        "Asia Pacific performance",
    ]
    
    for query in test_queries:
        print(f"🔍 Query: \"{query}\"")
        results = store.search(query, embedder, top_k=2)
        print_search_results(results, max_text_length=80)
        print()
    
    # =========================================================================
    # SUMMARY
    # =========================================================================
    print("=" * 60)
    print("RAG PIPELINE COMPLETE")
    print("=" * 60)
    print()
    print("Summary:")
    print(f"  • Documents ingested: 2")
    print(f"  • Chunks created: {len(chunks)}")
    print(f"  • Embeddings generated: {len(ids)}")
    print(f"  • Vector store saved: data/vector_store.json")
    print()
    print("Note: Using mock embeddings - results are not semantic.")
    print("      For real semantic search, use OpenAI or SentenceTransformers.")
    print()
    
    return store, embedder


if __name__ == "__main__":
    run_rag_pipeline()
