"""
AI Workflow Automation Agent - Vector Store

This module stores embeddings and allows searching for similar texts.

WHAT IS A VECTOR STORE?
- A database for embeddings (vectors)
- Allows fast "similarity search"
- Given a query, finds the most similar stored texts

SIMPLE IMPLEMENTATION:
We use a basic Python list + linear search.
For production, you'd use FAISS, Chroma, Pinecone, etc.

HOW SEARCH WORKS:
1. Convert query to embedding
2. Compare query embedding to all stored embeddings
3. Return the most similar ones
"""

import os
import sys
import json
import math

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.embeddings import cosine_similarity, create_embedder


# =============================================================================
# SIMPLE VECTOR STORE (In-Memory)
# =============================================================================

class SimpleVectorStore:
    """
    A simple vector store using Python lists.
    
    This is great for learning and small datasets.
    For production, use FAISS, Chroma, or Pinecone.
    
    Usage:
        store = SimpleVectorStore()
        store.add_texts(["Hello", "World"], embedder)
        results = store.search("Hi there", embedder, top_k=2)
    """
    
    def __init__(self):
        """Initialize an empty vector store."""
        # List to store all entries
        # Each entry: {"id": int, "text": str, "embedding": list, "metadata": dict}
        self.entries = []
        self.next_id = 0
    
    def add_text(self, text, embedding, metadata=None):
        """
        Add a single text and its embedding to the store.
        
        Args:
            text: The original text
            embedding: The embedding vector (list of floats)
            metadata: Optional dictionary of extra info
        
        Returns:
            The ID of the added entry
        """
        entry = {
            "id": self.next_id,
            "text": text,
            "embedding": embedding,
            "metadata": metadata or {}
        }
        
        self.entries.append(entry)
        self.next_id += 1
        
        return entry["id"]
    
    def add_texts(self, texts, embedder, metadata_list=None):
        """
        Add multiple texts to the store.
        
        Args:
            texts: List of text strings
            embedder: An embedder instance to create embeddings
            metadata_list: Optional list of metadata dicts (one per text)
        
        Returns:
            List of IDs for the added entries
        """
        # Generate embeddings for all texts
        embeddings = embedder.embed_texts(texts)
        
        if embeddings is None:
            print("❌ Failed to generate embeddings")
            return []
        
        # Add each text
        ids = []
        for i, (text, embedding) in enumerate(zip(texts, embeddings)):
            metadata = metadata_list[i] if metadata_list else None
            entry_id = self.add_text(text, embedding, metadata)
            ids.append(entry_id)
        
        return ids
    
    def add_chunks(self, chunks, embedder):
        """
        Add chunks (from document ingestion) to the store.
        
        Args:
            chunks: List of chunk dictionaries with 'content' and 'metadata'
            embedder: An embedder instance
        
        Returns:
            List of IDs for the added entries
        """
        texts = [chunk["content"] for chunk in chunks]
        metadata_list = [chunk["metadata"] for chunk in chunks]
        
        return self.add_texts(texts, embedder, metadata_list)
    
    def search(self, query, embedder, top_k=5):
        """
        Find the most similar texts to a query.
        
        Args:
            query: The search query (text)
            embedder: An embedder instance
            top_k: How many results to return
        
        Returns:
            List of results, each with: text, score, metadata
        """
        if len(self.entries) == 0:
            print("⚠️  Vector store is empty")
            return []
        
        # Step 1: Embed the query
        query_embedding = embedder.embed_text(query)
        
        if query_embedding is None:
            print("❌ Failed to embed query")
            return []
        
        # Step 2: Calculate similarity to all entries
        scored_entries = []
        for entry in self.entries:
            similarity = cosine_similarity(query_embedding, entry["embedding"])
            scored_entries.append({
                "id": entry["id"],
                "text": entry["text"],
                "score": similarity,
                "metadata": entry["metadata"]
            })
        
        # Step 3: Sort by similarity (highest first)
        scored_entries.sort(key=lambda x: x["score"], reverse=True)
        
        # Step 4: Return top_k results
        return scored_entries[:top_k]
    
    def get_by_id(self, entry_id):
        """Get an entry by its ID."""
        for entry in self.entries:
            if entry["id"] == entry_id:
                return entry
        return None
    
    def count(self):
        """Return the number of entries in the store."""
        return len(self.entries)
    
    def clear(self):
        """Remove all entries from the store."""
        self.entries = []
        self.next_id = 0
    
    # =========================================================================
    # PERSISTENCE (Save/Load)
    # =========================================================================
    
    def save(self, file_path):
        """
        Save the vector store to a JSON file.
        
        Args:
            file_path: Path to save the store
        """
        data = {
            "entries": self.entries,
            "next_id": self.next_id
        }
        
        # Make sure directory exists
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        
        print(f"✓ Saved {len(self.entries)} entries to {file_path}")
    
    def load(self, file_path):
        """
        Load the vector store from a JSON file.
        
        Args:
            file_path: Path to load from
        """
        if not os.path.exists(file_path):
            print(f"❌ File not found: {file_path}")
            return False
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        self.entries = data["entries"]
        self.next_id = data["next_id"]
        
        print(f"✓ Loaded {len(self.entries)} entries from {file_path}")
        return True


# =============================================================================
# PRETTY PRINT SEARCH RESULTS
# =============================================================================

def print_search_results(results, max_text_length=100):
    """
    Print search results in a readable format.
    
    Args:
        results: List of search results
        max_text_length: Maximum text to show per result
    """
    print(f"Found {len(results)} results:")
    print("-" * 60)
    
    for i, result in enumerate(results):
        score = result["score"]
        text = result["text"]
        
        # Truncate text if too long
        if len(text) > max_text_length:
            text = text[:max_text_length] + "..."
        
        # Format score as percentage
        score_pct = score * 100
        
        print(f"\n  {i+1}. Score: {score_pct:.1f}%")
        print(f"     Text: {text}")
        
        if result["metadata"]:
            source = result["metadata"].get("source", "unknown")
            print(f"     Source: {source}")


# =============================================================================
# TEST THE VECTOR STORE
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("VECTOR STORE TEST")
    print("=" * 60)
    print()
    
    # Create embedder and vector store
    embedder = create_embedder("mock")
    store = SimpleVectorStore()
    
    print(f"Embedder: {embedder.name}")
    print(f"Store entries: {store.count()}")
    print()
    
    # Add some sample texts
    sample_texts = [
        "Machine learning is a subset of artificial intelligence",
        "Python is a popular programming language",
        "Dogs are loyal pets that love their owners",
        "The stock market experienced volatility today",
        "Deep learning uses neural networks with many layers",
        "Cats are independent animals that enjoy sleeping",
        "JavaScript is used for web development",
        "The weather forecast predicts rain tomorrow",
    ]
    
    print("Adding sample texts...")
    for text in sample_texts:
        print(f"  • {text[:50]}...")
    print()
    
    # Add texts to store
    ids = store.add_texts(sample_texts, embedder)
    print(f"Added {len(ids)} texts to store")
    print(f"Store now has {store.count()} entries")
    print()
    
    # Test search
    print("=" * 60)
    print("SEARCH TEST")
    print("=" * 60)
    print()
    
    queries = [
        "What is AI?",
        "Tell me about pets",
        "Programming languages",
    ]
    
    for query in queries:
        print(f"Query: \"{query}\"")
        results = store.search(query, embedder, top_k=3)
        print_search_results(results)
        print()
    
    # Test save/load
    print("=" * 60)
    print("PERSISTENCE TEST")
    print("=" * 60)
    print()
    
    store.save("data/vector_store.json")
    
    # Create new store and load
    new_store = SimpleVectorStore()
    new_store.load("data/vector_store.json")
    print(f"New store has {new_store.count()} entries")
    
    print()
    print("=" * 60)
    print("VECTOR STORE TEST COMPLETE")
    print("=" * 60)
