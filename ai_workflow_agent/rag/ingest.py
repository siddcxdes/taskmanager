"""
AI Workflow Automation Agent - Document Ingestion Pipeline

This module combines loading and chunking into a complete pipeline.

PIPELINE FLOW:
1. Load document(s) from file(s)
2. Chunk each document
3. Return chunks ready for embedding

This is the bridge between raw files and the vector database.
"""

import os
import sys

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from rag.loader import load_document, load_documents_from_folder
from rag.chunker import chunk_document


# =============================================================================
# INGEST A SINGLE DOCUMENT
# =============================================================================

def ingest_document(file_path, chunk_size=1000, chunk_method="paragraphs"):
    """
    Load and chunk a single document.
    
    Args:
        file_path: Path to the document
        chunk_size: Maximum characters per chunk
        chunk_method: "paragraphs", "sentences", or "characters"
    
    Returns:
        List of chunk dictionaries, each with 'content' and 'metadata'
    
    Example:
        chunks = ingest_document("report.pdf")
        for chunk in chunks:
            print(chunk['content'][:100])
    """
    print(f"📄 Ingesting: {file_path}")
    
    # Step 1: Load the document
    document = load_document(file_path)
    
    if document is None:
        print(f"   ❌ Failed to load document")
        return []
    
    print(f"   ✓ Loaded ({document['metadata']['characters']} characters)")
    
    # Step 2: Chunk the document
    chunks = chunk_document(document, method=chunk_method, chunk_size=chunk_size)
    
    print(f"   ✓ Created {len(chunks)} chunks")
    
    return chunks


# =============================================================================
# INGEST MULTIPLE DOCUMENTS
# =============================================================================

def ingest_folder(folder_path, chunk_size=1000, chunk_method="paragraphs"):
    """
    Load and chunk all documents in a folder.
    
    Args:
        folder_path: Path to the folder containing documents
        chunk_size: Maximum characters per chunk
        chunk_method: Chunking method to use
    
    Returns:
        List of all chunks from all documents
    """
    print(f"📁 Ingesting folder: {folder_path}")
    print()
    
    all_chunks = []
    
    # Get all documents
    documents = load_documents_from_folder(folder_path)
    
    if not documents:
        print("   ❌ No documents found")
        return []
    
    print()
    print(f"   Found {len(documents)} documents")
    print()
    
    # Chunk each document
    for doc in documents:
        source = doc['metadata']['source']
        chunks = chunk_document(doc, method=chunk_method, chunk_size=chunk_size)
        all_chunks.extend(chunks)
        print(f"   • {os.path.basename(source)}: {len(chunks)} chunks")
    
    print()
    print(f"   Total chunks: {len(all_chunks)}")
    
    return all_chunks


# =============================================================================
# PRETTY PRINT CHUNKS
# =============================================================================

def print_chunks(chunks, show_content=True, max_content_length=100):
    """
    Print chunks in a readable format.
    
    Args:
        chunks: List of chunk dictionaries
        show_content: Whether to show chunk content
        max_content_length: Maximum content to show per chunk
    """
    print(f"Total chunks: {len(chunks)}")
    print("-" * 60)
    
    for i, chunk in enumerate(chunks):
        print(f"\nChunk {i + 1}:")
        print(f"  Source: {chunk['metadata'].get('source', 'unknown')}")
        print(f"  Index: {chunk['metadata'].get('chunk_index', '?')}/{chunk['metadata'].get('total_chunks', '?')}")
        print(f"  Characters: {chunk['metadata'].get('characters', len(chunk['content']))}")
        
        if show_content:
            content = chunk['content']
            if len(content) > max_content_length:
                content = content[:max_content_length] + "..."
            print(f"  Content: {content}")


# =============================================================================
# TEST THE PIPELINE
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("DOCUMENT INGESTION PIPELINE TEST")
    print("=" * 60)
    print()
    
    # Test with our sample documents
    folder_path = "data/documents"
    
    # Ingest all documents in the folder
    chunks = ingest_folder(folder_path, chunk_size=500)
    
    print()
    print("=" * 60)
    print("CHUNKS CREATED:")
    print("=" * 60)
    print_chunks(chunks, show_content=True, max_content_length=80)
    
    print()
    print("=" * 60)
    print("INGESTION PIPELINE TEST COMPLETE")
    print("=" * 60)
    print()
    print("Next step: Create embeddings from these chunks (Step 5)")
