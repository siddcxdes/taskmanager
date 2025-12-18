"""
AI Workflow Automation Agent - Document Loader

This module reads documents from files and extracts their text content.
Supported formats:
- Plain text (.txt)
- Markdown (.md)
- PDF (.pdf)

Each loader function returns a dictionary with:
{
    "content": "the text content",
    "metadata": {
        "source": "filename",
        "type": "file type",
        "pages": number (for PDFs)
    }
}
"""

import os


# =============================================================================
# TEXT FILE LOADER
# =============================================================================

def load_text_file(file_path):
    """
    Load a plain text file (.txt).
    
    Args:
        file_path: Path to the text file
    
    Returns:
        Dictionary with content and metadata
    
    Example:
        doc = load_text_file("notes.txt")
        print(doc["content"])  # The file contents
    """
    # Check if file exists
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return None
    
    # Read the file
    try:
        # 'r' means read mode, encoding='utf-8' handles special characters
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        return {
            "content": content,
            "metadata": {
                "source": file_path,
                "type": "text",
                "characters": len(content)
            }
        }
    
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return None


# =============================================================================
# MARKDOWN FILE LOADER
# =============================================================================

def load_markdown_file(file_path):
    """
    Load a Markdown file (.md).
    
    Markdown is just text with special formatting characters.
    We load it the same way as a text file.
    
    Args:
        file_path: Path to the markdown file
    
    Returns:
        Dictionary with content and metadata
    """
    # Check if file exists
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return None
    
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            content = file.read()
        
        return {
            "content": content,
            "metadata": {
                "source": file_path,
                "type": "markdown",
                "characters": len(content)
            }
        }
    
    except Exception as e:
        print(f"❌ Error reading file: {e}")
        return None


# =============================================================================
# PDF FILE LOADER
# =============================================================================

def load_pdf_file(file_path):
    """
    Load a PDF file and extract its text.
    
    This requires the PyPDF2 library:
        pip install PyPDF2
    
    Args:
        file_path: Path to the PDF file
    
    Returns:
        Dictionary with content and metadata
    """
    # Check if file exists
    if not os.path.exists(file_path):
        print(f"❌ File not found: {file_path}")
        return None
    
    # Try to import PyPDF2
    try:
        import PyPDF2
    except ImportError:
        print("❌ PyPDF2 not installed. Run: pip install PyPDF2")
        return None
    
    try:
        # Open the PDF file in binary mode ('rb')
        with open(file_path, 'rb') as file:
            # Create a PDF reader object
            reader = PyPDF2.PdfReader(file)
            
            # Get number of pages
            num_pages = len(reader.pages)
            
            # Extract text from each page
            all_text = []
            for page_num in range(num_pages):
                page = reader.pages[page_num]
                text = page.extract_text()
                if text:
                    all_text.append(text)
            
            # Combine all pages
            content = "\n\n".join(all_text)
        
        return {
            "content": content,
            "metadata": {
                "source": file_path,
                "type": "pdf",
                "pages": num_pages,
                "characters": len(content)
            }
        }
    
    except Exception as e:
        print(f"❌ Error reading PDF: {e}")
        return None


# =============================================================================
# UNIVERSAL LOADER (AUTO-DETECT FILE TYPE)
# =============================================================================

def load_document(file_path):
    """
    Load a document, automatically detecting the file type.
    
    Args:
        file_path: Path to any supported document
    
    Returns:
        Dictionary with content and metadata
    
    Example:
        doc = load_document("report.pdf")
        doc = load_document("notes.txt")
        doc = load_document("readme.md")
    """
    # Get the file extension
    _, extension = os.path.splitext(file_path)
    extension = extension.lower()  # Make lowercase for comparison
    
    # Choose the right loader based on extension
    if extension == '.txt':
        return load_text_file(file_path)
    elif extension == '.md':
        return load_markdown_file(file_path)
    elif extension == '.pdf':
        return load_pdf_file(file_path)
    else:
        print(f"❌ Unsupported file type: {extension}")
        print("   Supported types: .txt, .md, .pdf")
        return None


# =============================================================================
# LOAD MULTIPLE DOCUMENTS
# =============================================================================

def load_documents_from_folder(folder_path, extensions=None):
    """
    Load all documents from a folder.
    
    Args:
        folder_path: Path to the folder
        extensions: List of extensions to include, e.g., ['.txt', '.pdf']
                   If None, loads all supported types
    
    Returns:
        List of document dictionaries
    
    Example:
        docs = load_documents_from_folder("./documents")
        print(f"Loaded {len(docs)} documents")
    """
    if extensions is None:
        extensions = ['.txt', '.md', '.pdf']
    
    # Check if folder exists
    if not os.path.exists(folder_path):
        print(f"❌ Folder not found: {folder_path}")
        return []
    
    documents = []
    
    # List all files in the folder
    for filename in os.listdir(folder_path):
        # Get the file extension
        _, ext = os.path.splitext(filename)
        
        # Check if it's a supported type
        if ext.lower() in extensions:
            file_path = os.path.join(folder_path, filename)
            doc = load_document(file_path)
            if doc:
                documents.append(doc)
                print(f"   ✓ Loaded: {filename}")
    
    return documents


# =============================================================================
# TEST THE LOADERS
# =============================================================================

if __name__ == "__main__":
    print("=" * 60)
    print("DOCUMENT LOADER TEST")
    print("=" * 60)
    print()
    
    # Create a test text file
    test_content = """This is a test document.

It has multiple paragraphs to demonstrate how
our document loader works.

Key points:
- Point one: Testing is important
- Point two: Documents come in many formats
- Point three: We need to handle them all

The end of the test document."""
    
    test_file = "data/documents/test_document.txt"
    
    # Make sure directory exists
    os.makedirs(os.path.dirname(test_file), exist_ok=True)
    
    # Write test file
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write(test_content)
    
    print(f"Created test file: {test_file}")
    print()
    
    # Load and display
    print("Loading the test document...")
    doc = load_document(test_file)
    
    if doc:
        print()
        print("DOCUMENT LOADED SUCCESSFULLY:")
        print("-" * 40)
        print(f"Source: {doc['metadata']['source']}")
        print(f"Type: {doc['metadata']['type']}")
        print(f"Characters: {doc['metadata']['characters']}")
        print()
        print("Content preview (first 200 chars):")
        print(doc['content'][:200])
        print()
    
    print("=" * 60)
    print("DOCUMENT LOADER TEST COMPLETE")
    print("=" * 60)
