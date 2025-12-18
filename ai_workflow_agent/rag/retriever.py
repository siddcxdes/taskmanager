"""
AI Workflow Automation Agent - Retriever

This module provides the retrieval part of RAG (Retrieval Augmented Generation).

WHAT IS RAG?
RAG = Retrieval Augmented Generation

Instead of asking the LLM to answer from memory:
1. RETRIEVE relevant chunks from our documents
2. AUGMENT the prompt with this context
3. GENERATE an answer based on real data

WHY RAG?
- LLMs can hallucinate (make things up)
- LLMs have knowledge cutoff dates
- Your documents contain specific information LLMs don't know
- RAG grounds the LLM's responses in your actual data

FLOW:
    User Query
        ↓
    [Retriever] → Search vector store
        ↓
    Relevant Chunks
        ↓
    [Format as Context]
        ↓
    [Planner receives: Goal + Context]
        ↓
    Better, grounded plan
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.embeddings import create_embedder
from rag.vector_store import SimpleVectorStore
from rag.ingest import ingest_folder


# =============================================================================
# RETRIEVER CLASS
# =============================================================================

class Retriever:
    """
    The Retriever finds relevant document chunks for a query.
    
    It wraps the vector store and provides a simple interface.
    
    Usage:
        retriever = Retriever()
        retriever.load_store("data/vector_store.json")
        results = retriever.retrieve("What is the revenue?", top_k=3)
    """
    
    def __init__(self, embedder_provider="mock", embedder_kwargs=None):
        """
        Initialize the Retriever.
        
        Args:
            embedder_provider: Which embedder to use ("mock", "openai", etc.)
            embedder_kwargs: Additional arguments for the embedder
        """
        self.embedder = create_embedder(
            embedder_provider, 
            **(embedder_kwargs or {})
        )
        self.store = SimpleVectorStore()
        self.is_loaded = False
    
    def load_store(self, store_path):
        """
        Load a previously saved vector store.
        
        Args:
            store_path: Path to the saved store JSON file
        
        Returns:
            True if loaded successfully, False otherwise
        """
        success = self.store.load(store_path)
        self.is_loaded = success
        return success
    
    def index_folder(self, folder_path, chunk_size=500):
        """
        Index all documents in a folder.
        
        This creates embeddings for all chunks and stores them.
        
        Args:
            folder_path: Path to folder containing documents
            chunk_size: Maximum characters per chunk
        
        Returns:
            Number of chunks indexed
        """
        print(f"📚 Indexing folder: {folder_path}")
        
        # Ingest documents into chunks
        chunks = ingest_folder(folder_path, chunk_size=chunk_size)
        
        if not chunks:
            print("   ❌ No chunks created")
            return 0
        
        # Add chunks to vector store
        ids = self.store.add_chunks(chunks, self.embedder)
        self.is_loaded = True
        
        print(f"   ✓ Indexed {len(ids)} chunks")
        return len(ids)
    
    def save_store(self, store_path):
        """
        Save the vector store to disk.
        
        Args:
            store_path: Path to save the store
        """
        self.store.save(store_path)
    
    def retrieve(self, query, top_k=5):
        """
        Retrieve the most relevant chunks for a query.
        
        Args:
            query: The search query (natural language)
            top_k: How many chunks to retrieve
        
        Returns:
            List of result dictionaries with 'text', 'score', 'metadata'
        """
        if not self.is_loaded and self.store.count() == 0:
            print("⚠️  No documents indexed. Call index_folder() or load_store() first.")
            return []
        
        results = self.store.search(query, self.embedder, top_k=top_k)
        return results
    
    def retrieve_as_context(self, query, top_k=5, max_context_length=2000):
        """
        Retrieve chunks and format them as context for the LLM.
        
        This is the main method for RAG - it returns a formatted string
        that can be passed to the planner.
        
        Args:
            query: The search query
            top_k: How many chunks to retrieve
            max_context_length: Maximum total characters for context
        
        Returns:
            Formatted context string
        """
        results = self.retrieve(query, top_k=top_k)
        
        if not results:
            return "No relevant documents found."
        
        # Format results as context
        context = format_context(results, max_length=max_context_length)
        return context


# =============================================================================
# CONTEXT FORMATTING
# =============================================================================

def format_context(results, max_length=2000, include_scores=False):
    """
    Format retrieved results as a context string for the LLM.
    
    Args:
        results: List of retrieval results
        max_length: Maximum total characters
        include_scores: Whether to include similarity scores
    
    Returns:
        Formatted context string
    
    Example output:
        [Document 1 - quarterly_report.md]
        Revenue was $12.5 million in Q4...
        
        [Document 2 - quarterly_report.md]
        The Asia Pacific region showed 22% growth...
    """
    if not results:
        return "No relevant context found."
    
    formatted_parts = []
    total_length = 0
    
    for i, result in enumerate(results):
        # Get source from metadata
        source = result.get("metadata", {}).get("source", "unknown")
        source = os.path.basename(source)  # Just the filename
        
        # Build header
        if include_scores:
            score_pct = result["score"] * 100
            header = f"[Document {i+1} - {source} (relevance: {score_pct:.1f}%)]"
        else:
            header = f"[Document {i+1} - {source}]"
        
        # Get content
        content = result["text"]
        
        # Build full part
        part = f"{header}\n{content}"
        
        # Check length limit
        if total_length + len(part) > max_length:
            # Truncate this part to fit
            remaining = max_length - total_length - len(header) - 10
            if remaining > 100:  # Only include if meaningful
                content = content[:remaining] + "..."
                part = f"{header}\n{content}"
                formatted_parts.append(part)
            break
        
        formatted_parts.append(part)
        total_length += len(part)
    
    return "\n\n".join(formatted_parts)


def format_context_simple(results, max_length=2000):
    """
    Format context in a simpler way - just the text, no headers.
    
    Useful when you want minimal formatting.
    """
    if not results:
        return "No relevant context found."
    
    texts = []
    total_length = 0
    
    for result in results:
        text = result["text"]
        if total_length + len(text) > max_length:
            remaining = max_length - total_length
            if remaining > 100:
                texts.append(text[:remaining] + "...")
            break
        texts.append(text)
        total_length += len(text)
    
    return "\n\n---\n\n".join(texts)


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

def create_retriever(store_path=None, folder_path=None, embedder="mock"):
    """
    Create a retriever, optionally loading a store or indexing a folder.
    
    Args:
        store_path: Path to existing vector store to load
        folder_path: Path to folder to index (if no store_path)
        embedder: Which embedder to use
    
    Returns:
        Configured Retriever instance
    """
    retriever = Retriever(embedder_provider=embedder)
    
    if store_path and os.path.exists(store_path):
        retriever.load_store(store_path)
    elif folder_path:
        retriever.index_folder(folder_path)
    
    return retriever


# =============================================================================
# TEST THE RETRIEVER
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("RETRIEVER TEST")
    print("=" * 60)
    print()
    
    # Create retriever
    retriever = Retriever(embedder_provider="mock")
    
    # Try to load existing store, or index fresh
    store_path = "data/vector_store.json"
    
    if os.path.exists(store_path):
        print("Loading existing vector store...")
        retriever.load_store(store_path)
    else:
        print("Indexing documents...")
        retriever.index_folder("data/documents")
        retriever.save_store(store_path)
    
    print()
    print(f"Vector store has {retriever.store.count()} entries")
    print()
    
    # Test retrieval
    test_queries = [
        "What was the Q4 revenue?",
        "Tell me about regional performance",
        "What challenges were mentioned?",
    ]
    
    for query in test_queries:
        print("=" * 60)
        print(f"Query: \"{query}\"")
        print("=" * 60)
        
        # Get raw results
        results = retriever.retrieve(query, top_k=2)
        print(f"\nFound {len(results)} results")
        
        # Get formatted context
        context = retriever.retrieve_as_context(query, top_k=2)
        print(f"\nFormatted context for LLM:")
        print("-" * 40)
        print(context[:500] + "..." if len(context) > 500 else context)
        print()
    
    print("=" * 60)
    print("RETRIEVER TEST COMPLETE")
    print("=" * 60)
