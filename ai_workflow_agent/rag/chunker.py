"""
AI Workflow Automation Agent - Text Chunker

This module splits large texts into smaller chunks.

WHY CHUNK?
1. LLMs have token limits - can't process huge documents at once
2. Smaller chunks = more precise retrieval
3. Better memory management

CHUNKING STRATEGIES:
1. Fixed size: Split every N characters (simple but can cut mid-sentence)
2. Sentence-based: Split on sentence boundaries
3. Paragraph-based: Split on paragraph boundaries (best for meaning)
4. Overlap: Chunks overlap to preserve context at boundaries

We use paragraph-based chunking with character limits.
"""


# =============================================================================
# SIMPLE CHARACTER-BASED CHUNKING
# =============================================================================

def chunk_by_characters(text, chunk_size=500, overlap=50):
    """
    Split text into chunks of approximately chunk_size characters.
    
    Args:
        text: The text to chunk
        chunk_size: Maximum characters per chunk (default 500)
        overlap: Characters to overlap between chunks (default 50)
    
    Returns:
        List of text chunks
    
    Example:
        chunks = chunk_by_characters("Long text here...", chunk_size=100)
        # Returns: ["First 100 chars...", "Next 100 chars...", ...]
    """
    # Handle empty text
    if not text or len(text) == 0:
        return []
    
    # If text is smaller than chunk_size, return as single chunk
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        # Get a chunk
        end = start + chunk_size
        chunk = text[start:end]
        
        # Add to list
        chunks.append(chunk)
        
        # Move start position, accounting for overlap
        start = end - overlap
        
        # Prevent infinite loop if overlap >= chunk_size
        if overlap >= chunk_size:
            start = end
    
    return chunks


# =============================================================================
# SENTENCE-BASED CHUNKING
# =============================================================================

def split_into_sentences(text):
    """
    Split text into sentences.
    
    This is a simple approach - for production, consider using
    a proper NLP library like spaCy or NLTK.
    
    Args:
        text: The text to split
    
    Returns:
        List of sentences
    """
    # Simple sentence splitting on common endings
    # This is not perfect but works for most cases
    import re
    
    # Split on period, exclamation, or question mark followed by space or end
    sentences = re.split(r'(?<=[.!?])\s+', text)
    
    # Clean up empty strings
    sentences = [s.strip() for s in sentences if s.strip()]
    
    return sentences


def chunk_by_sentences(text, max_chunk_size=500):
    """
    Split text into chunks, respecting sentence boundaries.
    
    This ensures we don't cut sentences in the middle.
    
    Args:
        text: The text to chunk
        max_chunk_size: Maximum characters per chunk
    
    Returns:
        List of text chunks
    """
    sentences = split_into_sentences(text)
    
    if not sentences:
        return []
    
    chunks = []
    current_chunk = ""
    
    for sentence in sentences:
        # Would adding this sentence exceed the limit?
        if len(current_chunk) + len(sentence) + 1 > max_chunk_size:
            # Save current chunk if not empty
            if current_chunk:
                chunks.append(current_chunk.strip())
            # Start new chunk with this sentence
            current_chunk = sentence
        else:
            # Add sentence to current chunk
            if current_chunk:
                current_chunk += " " + sentence
            else:
                current_chunk = sentence
    
    # Don't forget the last chunk
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks


# =============================================================================
# PARAGRAPH-BASED CHUNKING (RECOMMENDED)
# =============================================================================

def split_into_paragraphs(text):
    """
    Split text into paragraphs.
    
    Paragraphs are separated by blank lines (two newlines).
    
    Args:
        text: The text to split
    
    Returns:
        List of paragraphs
    """
    # Split on double newlines (paragraph breaks)
    paragraphs = text.split('\n\n')
    
    # Clean up: remove empty paragraphs, strip whitespace
    paragraphs = [p.strip() for p in paragraphs if p.strip()]
    
    return paragraphs


def chunk_by_paragraphs(text, max_chunk_size=1000, min_chunk_size=100):
    """
    Split text into chunks, respecting paragraph boundaries.
    
    This is the BEST approach for preserving meaning.
    
    Args:
        text: The text to chunk
        max_chunk_size: Maximum characters per chunk
        min_chunk_size: Minimum characters per chunk (combine small paragraphs)
    
    Returns:
        List of text chunks
    """
    paragraphs = split_into_paragraphs(text)
    
    if not paragraphs:
        return []
    
    chunks = []
    current_chunk = ""
    
    for paragraph in paragraphs:
        # If paragraph alone is bigger than max, split it by sentences
        if len(paragraph) > max_chunk_size:
            # Save current chunk first
            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""
            # Split the large paragraph by sentences
            sub_chunks = chunk_by_sentences(paragraph, max_chunk_size)
            chunks.extend(sub_chunks)
            continue
        
        # Would adding this paragraph exceed the limit?
        if len(current_chunk) + len(paragraph) + 2 > max_chunk_size:
            # Save current chunk
            if current_chunk:
                chunks.append(current_chunk.strip())
            # Start new chunk
            current_chunk = paragraph
        else:
            # Add paragraph to current chunk
            if current_chunk:
                current_chunk += "\n\n" + paragraph
            else:
                current_chunk = paragraph
    
    # Don't forget the last chunk
    if current_chunk:
        chunks.append(current_chunk.strip())
    
    return chunks


# =============================================================================
# MAIN CHUNKING FUNCTION
# =============================================================================

def chunk_text(text, method="paragraphs", chunk_size=1000, overlap=50):
    """
    Split text into chunks using the specified method.
    
    Args:
        text: The text to chunk
        method: "characters", "sentences", or "paragraphs"
        chunk_size: Maximum size per chunk
        overlap: Overlap for character-based chunking
    
    Returns:
        List of text chunks
    
    Example:
        chunks = chunk_text(long_document, method="paragraphs")
    """
    if method == "characters":
        return chunk_by_characters(text, chunk_size, overlap)
    elif method == "sentences":
        return chunk_by_sentences(text, chunk_size)
    elif method == "paragraphs":
        return chunk_by_paragraphs(text, chunk_size)
    else:
        print(f"❌ Unknown chunking method: {method}")
        print("   Available methods: characters, sentences, paragraphs")
        return []


def chunk_document(document, method="paragraphs", chunk_size=1000):
    """
    Chunk a document loaded by our loader.
    
    Args:
        document: Document dictionary from loader (has 'content' and 'metadata')
        method: Chunking method
        chunk_size: Maximum chunk size
    
    Returns:
        List of chunk dictionaries, each with content and metadata
    """
    if not document or 'content' not in document:
        return []
    
    # Get chunks
    text_chunks = chunk_text(document['content'], method, chunk_size)
    
    # Add metadata to each chunk
    chunks = []
    for i, chunk_text_content in enumerate(text_chunks):
        chunks.append({
            "content": chunk_text_content,
            "metadata": {
                "source": document['metadata'].get('source', 'unknown'),
                "chunk_index": i,
                "total_chunks": len(text_chunks),
                "characters": len(chunk_text_content)
            }
        })
    
    return chunks


# =============================================================================
# TEST THE CHUNKER
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TEXT CHUNKER TEST")
    print("=" * 60)
    print()
    
    # Sample long text
    sample_text = """
Introduction to Machine Learning

Machine learning is a subset of artificial intelligence (AI) that provides systems the ability to automatically learn and improve from experience without being explicitly programmed. Machine learning focuses on the development of computer programs that can access data and use it to learn for themselves.

The Basics

The process of learning begins with observations or data, such as examples, direct experience, or instruction, in order to look for patterns in data and make better decisions in the future based on the examples that we provide. The primary aim is to allow the computers to learn automatically without human intervention or assistance and adjust actions accordingly.

Types of Machine Learning

There are several types of machine learning algorithms:

1. Supervised Learning: The algorithm learns from labeled training data, and makes predictions based on that data. For example, an algorithm could be trained on data with labeled examples of spam and non-spam emails.

2. Unsupervised Learning: The algorithm is given data without explicit instructions on what to do with it. The system tries to learn without a teacher. For example, clustering algorithms can group similar items together.

3. Reinforcement Learning: The algorithm learns by interacting with an environment and receiving feedback. It learns to achieve a goal in an uncertain, potentially complex environment.

Applications

Machine learning has many practical applications that drive real business results. Companies like Google and Amazon use machine learning to recommend products, detect fraud, and improve search results. Self-driving cars use machine learning to navigate roads safely.

Conclusion

Machine learning is transforming how we interact with technology. As algorithms improve and more data becomes available, we can expect even more innovative applications in the future.
"""
    
    print("Original text length:", len(sample_text), "characters")
    print()
    
    # Test different chunking methods
    print("=" * 60)
    print("METHOD 1: Character-based chunking (500 chars)")
    print("=" * 60)
    chunks = chunk_by_characters(sample_text, chunk_size=500, overlap=50)
    print(f"Number of chunks: {len(chunks)}")
    for i, chunk in enumerate(chunks):
        print(f"\n--- Chunk {i+1} ({len(chunk)} chars) ---")
        print(chunk[:100] + "..." if len(chunk) > 100 else chunk)
    
    print("\n" + "=" * 60)
    print("METHOD 2: Sentence-based chunking (500 chars)")
    print("=" * 60)
    chunks = chunk_by_sentences(sample_text, max_chunk_size=500)
    print(f"Number of chunks: {len(chunks)}")
    for i, chunk in enumerate(chunks):
        print(f"\n--- Chunk {i+1} ({len(chunk)} chars) ---")
        print(chunk[:100] + "..." if len(chunk) > 100 else chunk)
    
    print("\n" + "=" * 60)
    print("METHOD 3: Paragraph-based chunking (500 chars)")
    print("=" * 60)
    chunks = chunk_by_paragraphs(sample_text, max_chunk_size=500)
    print(f"Number of chunks: {len(chunks)}")
    for i, chunk in enumerate(chunks):
        print(f"\n--- Chunk {i+1} ({len(chunk)} chars) ---")
        print(chunk[:100] + "..." if len(chunk) > 100 else chunk)
    
    print("\n" + "=" * 60)
    print("CHUNKER TEST COMPLETE")
    print("=" * 60)
