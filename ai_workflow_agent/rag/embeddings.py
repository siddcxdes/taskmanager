"""
AI Workflow Automation Agent - Embeddings

This module converts text into numerical vectors (embeddings).

WHAT ARE EMBEDDINGS?
- Text → List of numbers (e.g., 384 or 1536 numbers)
- Similar texts → Similar numbers
- Allows semantic search (find by meaning, not just keywords)

EXAMPLE:
    text = "The quick brown fox"
    embedding = [0.23, -0.45, 0.12, ...]  # 384 numbers
    
    Similar texts will have similar embeddings.
    We can find similar texts by comparing these numbers.

PROVIDERS:
- mock: Simple hash-based embeddings for testing (no API needed)
- openai: OpenAI's text-embedding models (requires API key)
- sentence_transformers: Free local models (requires library)
"""

import os
import sys
import hashlib
import math

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# =============================================================================
# EMBEDDING DIMENSIONS
# =============================================================================
# Different models produce different sized embeddings

EMBEDDING_DIMENSIONS = {
    "mock": 384,                    # Our mock embedder
    "openai": 1536,                 # OpenAI text-embedding-ada-002
    "sentence_transformers": 384,   # all-MiniLM-L6-v2
}


# =============================================================================
# MOCK EMBEDDER (For testing without API)
# =============================================================================

class MockEmbedder:
    """
    A simple mock embedder for testing.
    
    This creates "fake" embeddings based on text hashing.
    It's not meaningful for real search, but lets us test the pipeline.
    
    How it works:
    1. Hash the text to get a number
    2. Use that number to generate pseudo-random values
    3. Normalize to create a unit vector
    """
    
    def __init__(self, dimension=384):
        """
        Initialize the mock embedder.
        
        Args:
            dimension: Size of embedding vectors (default 384)
        """
        self.dimension = dimension
        self.name = "mock"
    
    def embed_text(self, text):
        """
        Convert a single text into an embedding.
        
        Args:
            text: The text to embed
        
        Returns:
            List of floats (the embedding vector)
        """
        # Step 1: Hash the text to get a starting seed
        text_hash = hashlib.md5(text.encode()).hexdigest()
        seed = int(text_hash, 16) % (2**32)
        
        # Step 2: Generate pseudo-random numbers from the seed
        # Using a simple linear congruential generator
        embedding = []
        current = seed
        for _ in range(self.dimension):
            # LCG formula: next = (a * current + c) mod m
            current = (1103515245 * current + 12345) % (2**31)
            # Convert to float between -1 and 1
            value = (current / (2**31)) * 2 - 1
            embedding.append(value)
        
        # Step 3: Normalize to unit length (important for cosine similarity)
        embedding = self._normalize(embedding)
        
        return embedding
    
    def embed_texts(self, texts):
        """
        Convert multiple texts into embeddings.
        
        Args:
            texts: List of texts to embed
        
        Returns:
            List of embedding vectors
        """
        return [self.embed_text(text) for text in texts]
    
    def _normalize(self, vector):
        """
        Normalize a vector to unit length.
        
        This makes cosine similarity work correctly.
        """
        # Calculate magnitude (length) of vector
        magnitude = math.sqrt(sum(x**2 for x in vector))
        
        # Avoid division by zero
        if magnitude == 0:
            return vector
        
        # Divide each element by magnitude
        return [x / magnitude for x in vector]


# =============================================================================
# OPENAI EMBEDDER
# =============================================================================

class OpenAIEmbedder:
    """
    Create embeddings using OpenAI's API.
    
    Requires:
        pip install openai
    
    Models:
        - text-embedding-ada-002: 1536 dimensions, good quality
        - text-embedding-3-small: 1536 dimensions, newer
        - text-embedding-3-large: 3072 dimensions, best quality
    """
    
    def __init__(self, api_key=None, model="text-embedding-ada-002"):
        """
        Initialize the OpenAI embedder.
        
        Args:
            api_key: Your OpenAI API key
            model: Which embedding model to use
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.name = "openai"
        self.dimension = EMBEDDING_DIMENSIONS.get("openai", 1536)
        
        if not self.api_key:
            print("⚠️  Warning: No OpenAI API key provided")
            print("   Set OPENAI_API_KEY environment variable or pass api_key")
    
    def embed_text(self, text):
        """
        Convert a single text into an embedding using OpenAI.
        """
        try:
            from openai import OpenAI
        except ImportError:
            print("❌ OpenAI package not installed. Run: pip install openai")
            return None
        
        try:
            client = OpenAI(api_key=self.api_key)
            
            response = client.embeddings.create(
                model=self.model,
                input=text
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            print(f"❌ OpenAI embedding error: {e}")
            return None
    
    def embed_texts(self, texts):
        """
        Convert multiple texts into embeddings using OpenAI.
        
        More efficient than calling embed_text multiple times
        because it batches the API call.
        """
        try:
            from openai import OpenAI
        except ImportError:
            print("❌ OpenAI package not installed. Run: pip install openai")
            return None
        
        try:
            client = OpenAI(api_key=self.api_key)
            
            response = client.embeddings.create(
                model=self.model,
                input=texts
            )
            
            # Extract embeddings in order
            embeddings = [item.embedding for item in response.data]
            return embeddings
            
        except Exception as e:
            print(f"❌ OpenAI embedding error: {e}")
            return None


# =============================================================================
# SENTENCE TRANSFORMERS EMBEDDER (Free, Local)
# =============================================================================

class SentenceTransformerEmbedder:
    """
    Create embeddings using SentenceTransformers (free, runs locally).
    
    Requires:
        pip install sentence-transformers
    
    Popular models:
        - all-MiniLM-L6-v2: Fast, 384 dimensions
        - all-mpnet-base-v2: Better quality, 768 dimensions
    """
    
    def __init__(self, model_name="all-MiniLM-L6-v2"):
        """
        Initialize the SentenceTransformer embedder.
        
        Args:
            model_name: Which model to use
        """
        self.model_name = model_name
        self.name = "sentence_transformers"
        self.model = None
        self.dimension = 384  # Default for MiniLM
    
    def _load_model(self):
        """Load the model if not already loaded."""
        if self.model is None:
            try:
                from sentence_transformers import SentenceTransformer
                print(f"   Loading model: {self.model_name}...")
                self.model = SentenceTransformer(self.model_name)
                self.dimension = self.model.get_sentence_embedding_dimension()
            except ImportError:
                print("❌ sentence-transformers not installed.")
                print("   Run: pip install sentence-transformers")
                return False
        return True
    
    def embed_text(self, text):
        """Convert a single text into an embedding."""
        if not self._load_model():
            return None
        
        embedding = self.model.encode(text)
        return embedding.tolist()  # Convert numpy array to list
    
    def embed_texts(self, texts):
        """Convert multiple texts into embeddings."""
        if not self._load_model():
            return None
        
        embeddings = self.model.encode(texts)
        return [emb.tolist() for emb in embeddings]


# =============================================================================
# EMBEDDER FACTORY (Easy way to create embedders)
# =============================================================================

def create_embedder(provider="mock", **kwargs):
    """
    Create an embedder based on the provider name.
    
    Args:
        provider: "mock", "openai", or "sentence_transformers"
        **kwargs: Additional arguments for the embedder
    
    Returns:
        An embedder instance
    
    Example:
        embedder = create_embedder("mock")
        embedder = create_embedder("openai", api_key="sk-...")
    """
    if provider == "mock":
        return MockEmbedder(**kwargs)
    elif provider == "openai":
        return OpenAIEmbedder(**kwargs)
    elif provider == "sentence_transformers":
        return SentenceTransformerEmbedder(**kwargs)
    else:
        print(f"❌ Unknown provider: {provider}")
        print("   Available: mock, openai, sentence_transformers")
        return None


# =============================================================================
# SIMILARITY FUNCTIONS
# =============================================================================

def cosine_similarity(vec1, vec2):
    """
    Calculate cosine similarity between two vectors.
    
    Cosine similarity measures the angle between vectors:
    - 1.0 = identical direction (very similar)
    - 0.0 = perpendicular (unrelated)
    - -1.0 = opposite direction (very different)
    
    Args:
        vec1: First embedding vector
        vec2: Second embedding vector
    
    Returns:
        Similarity score between -1 and 1
    """
    # Calculate dot product
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    
    # Calculate magnitudes
    mag1 = math.sqrt(sum(a**2 for a in vec1))
    mag2 = math.sqrt(sum(b**2 for b in vec2))
    
    # Avoid division by zero
    if mag1 == 0 or mag2 == 0:
        return 0.0
    
    return dot_product / (mag1 * mag2)


def euclidean_distance(vec1, vec2):
    """
    Calculate Euclidean distance between two vectors.
    
    Smaller distance = more similar
    
    Args:
        vec1: First embedding vector
        vec2: Second embedding vector
    
    Returns:
        Distance (0 = identical)
    """
    return math.sqrt(sum((a - b)**2 for a, b in zip(vec1, vec2)))


# =============================================================================
# TEST THE EMBEDDERS
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("EMBEDDINGS TEST")
    print("=" * 60)
    print()
    
    # Test texts
    texts = [
        "The cat sat on the mat",
        "A dog played in the park",
        "Python is a programming language",
        "JavaScript is used for web development",
        "The kitten slept on the rug",  # Similar to first text
    ]
    
    print("Test texts:")
    for i, text in enumerate(texts):
        print(f"  {i+1}. {text}")
    print()
    
    # Create mock embedder
    embedder = create_embedder("mock")
    print(f"Using embedder: {embedder.name}")
    print(f"Embedding dimension: {embedder.dimension}")
    print()
    
    # Generate embeddings
    print("Generating embeddings...")
    embeddings = embedder.embed_texts(texts)
    print(f"Generated {len(embeddings)} embeddings")
    print(f"Each embedding has {len(embeddings[0])} numbers")
    print()
    
    # Show first few numbers of first embedding
    print("First embedding (first 10 numbers):")
    print(f"  {embeddings[0][:10]}")
    print()
    
    # Calculate similarities
    print("=" * 60)
    print("SIMILARITY COMPARISON")
    print("=" * 60)
    print()
    
    # Compare first text to all others
    print(f"Comparing text 1 ('{texts[0]}') to all others:")
    print("-" * 50)
    
    for i in range(1, len(texts)):
        similarity = cosine_similarity(embeddings[0], embeddings[i])
        print(f"  vs text {i+1}: {similarity:.4f} - '{texts[i][:40]}...'")
    
    print()
    print("Note: With mock embeddings, similarities are based on hash, not meaning.")
    print("      Real embedders (OpenAI, SentenceTransformers) capture actual meaning.")
    
    print()
    print("=" * 60)
    print("EMBEDDINGS TEST COMPLETE")
    print("=" * 60)
