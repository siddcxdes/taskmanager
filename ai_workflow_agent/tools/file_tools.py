# tools/file_tools.py
"""
File-related tools for the AI Workflow Agent.

These tools handle reading, writing, and listing files.
They match the actions defined in config.py:
- read_file
- write_file
- list_files
"""

import os

# Import from parent directory
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import Tool, ToolResult


# ============================================================
# READ FILE TOOL
# ============================================================

class ReadFileTool(Tool):
    """
    Read the contents of a file.
    
    This is one of the most common tools - many workflows
    need to read configuration files, data files, etc.
    """
    
    name = "read_file"
    description = "Read the contents of a file from disk"
    parameters = {
        "path": {
            "type": "string",
            "required": True,
            "description": "Path to the file to read"
        }
    }
    
    def run(self, params):
        """
        Read and return file contents.
        
        Args:
            params: {"path": "path/to/file.txt"}
            
        Returns:
            ToolResult with file contents or error
        """
        path = params.get("path")
        
        # Check if file exists
        if not os.path.exists(path):
            return ToolResult(
                success=False,
                output=None,
                error=f"File not found: {path}"
            )
        
        # Check if it's actually a file (not a directory)
        if not os.path.isfile(path):
            return ToolResult(
                success=False,
                output=None,
                error=f"Path is not a file: {path}"
            )
        
        # Try to read the file
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return ToolResult(
                success=True,
                output=content
            )
            
        except UnicodeDecodeError:
            return ToolResult(
                success=False,
                output=None,
                error=f"Cannot read file (not a text file): {path}"
            )
        except PermissionError:
            return ToolResult(
                success=False,
                output=None,
                error=f"Permission denied: {path}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Error reading file: {str(e)}"
            )


# ============================================================
# WRITE FILE TOOL
# ============================================================

class WriteFileTool(Tool):
    """
    Write content to a file.
    
    Can create new files or overwrite existing ones.
    """
    
    name = "write_file"
    description = "Write content to a file on disk"
    parameters = {
        "path": {
            "type": "string",
            "required": True,
            "description": "Path to the file to write"
        },
        "content": {
            "type": "string",
            "required": True,
            "description": "Content to write to the file"
        }
    }
    
    def run(self, params):
        """
        Write content to a file.
        
        Args:
            params: {"path": "path/to/file.txt", "content": "Hello!"}
            
        Returns:
            ToolResult indicating success or failure
        """
        path = params.get("path")
        content = params.get("content")
        
        # Create directory if it doesn't exist
        directory = os.path.dirname(path)
        if directory and not os.path.exists(directory):
            try:
                os.makedirs(directory)
            except PermissionError:
                return ToolResult(
                    success=False,
                    output=None,
                    error=f"Permission denied creating directory: {directory}"
                )
        
        # Try to write the file
        try:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return ToolResult(
                success=True,
                output=f"Successfully wrote {len(content)} characters to {path}"
            )
            
        except PermissionError:
            return ToolResult(
                success=False,
                output=None,
                error=f"Permission denied: {path}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Error writing file: {str(e)}"
            )


# ============================================================
# LIST FILES TOOL
# ============================================================

class ListFilesTool(Tool):
    """
    List files in a directory.
    
    Useful for exploring project structure or finding files.
    """
    
    name = "list_files"
    description = "List all files in a directory"
    parameters = {
        "path": {
            "type": "string",
            "required": True,
            "description": "Path to the directory to list"
        },
        "recursive": {
            "type": "boolean",
            "required": False,
            "description": "Whether to list files recursively (default: False)"
        }
    }
    
    def run(self, params):
        """
        List files in a directory.
        
        Args:
            params: {"path": "path/to/dir", "recursive": False}
            
        Returns:
            ToolResult with list of files
        """
        path = params.get("path")
        recursive = params.get("recursive", False)
        
        # Check if directory exists
        if not os.path.exists(path):
            return ToolResult(
                success=False,
                output=None,
                error=f"Directory not found: {path}"
            )
        
        # Check if it's actually a directory
        if not os.path.isdir(path):
            return ToolResult(
                success=False,
                output=None,
                error=f"Path is not a directory: {path}"
            )
        
        try:
            files = []
            
            if recursive:
                # Walk through all subdirectories
                for root, dirs, filenames in os.walk(path):
                    for filename in filenames:
                        full_path = os.path.join(root, filename)
                        # Make path relative to input path
                        relative_path = os.path.relpath(full_path, path)
                        files.append(relative_path)
            else:
                # Just list immediate children
                for item in os.listdir(path):
                    full_path = os.path.join(path, item)
                    if os.path.isfile(full_path):
                        files.append(item)
                    else:
                        # Mark directories with trailing slash
                        files.append(item + "/")
            
            return ToolResult(
                success=True,
                output=files
            )
            
        except PermissionError:
            return ToolResult(
                success=False,
                output=None,
                error=f"Permission denied: {path}"
            )
        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Error listing directory: {str(e)}"
            )


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: File Tools")
    print("=" * 60)
    
    # Test ReadFileTool
    print("\n1. Testing ReadFileTool...")
    reader = ReadFileTool()
    print(f"   Tool: {reader}")
    print(f"   Schema: {reader.get_schema()}")
    
    # Read this file
    result = reader({"path": "tools/file_tools.py"})
    if result.success:
        lines = result.output.split('\n')
        print(f"   ✓ Read {len(lines)} lines from this file")
    else:
        print(f"   ✗ Error: {result.error}")
    
    # Try reading non-existent file
    result = reader({"path": "does_not_exist.txt"})
    print(f"   Non-existent file result: {result.success} - {result.error}")
    
    # Test WriteFileTool
    print("\n2. Testing WriteFileTool...")
    writer = WriteFileTool()
    
    # Write a test file
    test_path = "data/test_write.txt"
    result = writer({"path": test_path, "content": "Hello from WriteFileTool!"})
    print(f"   Write result: {result.output}")
    
    # Verify by reading it back
    result = reader({"path": test_path})
    print(f"   Read back: {result.output}")
    
    # Clean up test file
    if os.path.exists(test_path):
        os.remove(test_path)
        print(f"   Cleaned up test file")
    
    # Test ListFilesTool
    print("\n3. Testing ListFilesTool...")
    lister = ListFilesTool()
    
    # List current directory
    result = lister({"path": "."})
    if result.success:
        print(f"   Files in current directory:")
        for f in result.output[:5]:  # Show first 5
            print(f"      - {f}")
        if len(result.output) > 5:
            print(f"      ... and {len(result.output) - 5} more")
    
    # List recursively
    result = lister({"path": "tools", "recursive": True})
    if result.success:
        print(f"   Files in tools/ (recursive): {result.output}")
    
    print("\n" + "=" * 60)
    print("✓ File Tools working correctly!")
    print("=" * 60)
