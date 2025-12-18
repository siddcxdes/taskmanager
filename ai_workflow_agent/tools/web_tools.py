# tools/web_tools.py
"""
Web-related tools for the AI Workflow Agent.

These are MOCK implementations for testing without real APIs.
In production, you would replace these with real API calls.

This matches:
- search_web action in config.py
- send_email action (mock)
- call_api action (mock)
"""

import os
import sys
import json
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tools.base import Tool, ToolResult


# ============================================================
# WEB SEARCH TOOL (MOCK)
# ============================================================

class WebSearchTool(Tool):
    """
    Mock web search tool for testing.
    
    In production, you would integrate with:
    - Google Custom Search API
    - Bing Search API
    - DuckDuckGo API
    - Tavily API (designed for AI agents)
    """
    
    name = "search_web"
    description = "Search the web for information (mock implementation)"
    parameters = {
        "query": {
            "type": "string",
            "required": True,
            "description": "Search query"
        },
        "max_results": {
            "type": "integer",
            "required": False,
            "description": "Maximum number of results (default: 5)"
        }
    }
    
    # Mock search results database
    MOCK_RESULTS = {
        "python": [
            {
                "title": "Python.org - Official Website",
                "url": "https://www.python.org",
                "snippet": "Python is a programming language that lets you work quickly and integrate systems more effectively."
            },
            {
                "title": "Python Tutorial - W3Schools",
                "url": "https://www.w3schools.com/python/",
                "snippet": "Python is a popular programming language. Python can be used on a server to create web applications."
            },
        ],
        "ai agent": [
            {
                "title": "What are AI Agents? - IBM",
                "url": "https://www.ibm.com/topics/ai-agents",
                "snippet": "AI agents are software programs that can autonomously perform tasks and make decisions."
            },
            {
                "title": "Building AI Agents - OpenAI",
                "url": "https://openai.com/blog/ai-agents",
                "snippet": "Learn how to build autonomous AI agents that can reason and take actions."
            },
        ],
        "weather": [
            {
                "title": "Weather.com - Local Weather Forecast",
                "url": "https://weather.com",
                "snippet": "Get the latest weather forecast for your location. Check current conditions and extended forecasts."
            },
        ],
    }
    
    def run(self, params):
        """
        Perform a mock web search.
        
        Args:
            params: {"query": "search terms", "max_results": 5}
            
        Returns:
            ToolResult with search results
        """
        query = params.get("query", "").lower()
        max_results = params.get("max_results", 5)
        
        if not query:
            return ToolResult(
                success=False,
                output=None,
                error="Empty search query"
            )
        
        # Find matching mock results
        results = []
        for keyword, mock_results in self.MOCK_RESULTS.items():
            if keyword in query:
                results.extend(mock_results)
        
        # If no specific matches, return generic result
        if not results:
            results = [
                {
                    "title": f"Search results for: {query}",
                    "url": f"https://example.com/search?q={query.replace(' ', '+')}",
                    "snippet": f"This is a mock search result for '{query}'. In production, this would return real search results."
                }
            ]
        
        # Limit results
        results = results[:max_results]
        
        return ToolResult(
            success=True,
            output={
                "query": query,
                "results": results,
                "count": len(results),
                "note": "This is a MOCK implementation. Replace with real search API for production."
            }
        )


# ============================================================
# SEND EMAIL TOOL (MOCK)
# ============================================================

class SendEmailTool(Tool):
    """
    Mock email sending tool for testing.
    
    In production, you would integrate with:
    - SMTP server
    - SendGrid API
    - Mailgun API
    - AWS SES
    """
    
    name = "send_email"
    description = "Send an email (mock implementation - does not actually send)"
    parameters = {
        "to": {
            "type": "string",
            "required": True,
            "description": "Recipient email address"
        },
        "subject": {
            "type": "string",
            "required": True,
            "description": "Email subject"
        },
        "body": {
            "type": "string",
            "required": True,
            "description": "Email body content"
        }
    }
    
    def run(self, params):
        """
        Mock sending an email.
        
        Args:
            params: {"to": "email@example.com", "subject": "...", "body": "..."}
            
        Returns:
            ToolResult indicating mock success
        """
        to = params.get("to", "")
        subject = params.get("subject", "")
        body = params.get("body", "")
        
        # Basic validation
        if "@" not in to:
            return ToolResult(
                success=False,
                output=None,
                error=f"Invalid email address: {to}"
            )
        
        # Mock sending (just log it)
        mock_email = {
            "to": to,
            "subject": subject,
            "body": body[:100] + "..." if len(body) > 100 else body,
            "sent_at": datetime.now().isoformat(),
            "status": "mock_sent"
        }
        
        return ToolResult(
            success=True,
            output={
                "message": f"Mock email sent to {to}",
                "email": mock_email,
                "note": "This is a MOCK implementation. Email was NOT actually sent."
            }
        )


# ============================================================
# API CALL TOOL (MOCK)
# ============================================================

class CallApiTool(Tool):
    """
    Mock API calling tool for testing.
    
    In production, you would use:
    - requests library
    - httpx library
    - aiohttp for async
    """
    
    name = "call_api"
    description = "Make an HTTP API call (mock implementation)"
    parameters = {
        "url": {
            "type": "string",
            "required": True,
            "description": "API endpoint URL"
        },
        "method": {
            "type": "string",
            "required": False,
            "description": "HTTP method (GET, POST, etc.). Default: GET"
        },
        "data": {
            "type": "object",
            "required": False,
            "description": "Data to send with request"
        }
    }
    
    def run(self, params):
        """
        Mock an API call.
        
        Args:
            params: {"url": "https://api.example.com", "method": "GET"}
            
        Returns:
            ToolResult with mock API response
        """
        url = params.get("url", "")
        method = params.get("method", "GET").upper()
        data = params.get("data", {})
        
        if not url:
            return ToolResult(
                success=False,
                output=None,
                error="URL is required"
            )
        
        # Validate URL format
        if not url.startswith(("http://", "https://")):
            return ToolResult(
                success=False,
                output=None,
                error=f"Invalid URL format: {url}"
            )
        
        # Mock response
        mock_response = {
            "status_code": 200,
            "url": url,
            "method": method,
            "data_sent": data,
            "response_body": {
                "message": "This is a mock API response",
                "timestamp": datetime.now().isoformat()
            },
            "note": "This is a MOCK implementation. No actual API call was made."
        }
        
        return ToolResult(
            success=True,
            output=mock_response
        )


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":
    print("=" * 60)
    print("TESTING: Web Tools")
    print("=" * 60)
    
    # Test WebSearchTool
    print("\n1. Testing WebSearchTool...")
    search = WebSearchTool()
    
    result = search({"query": "python programming"})
    if result.success:
        print(f"   Query: {result.output['query']}")
        print(f"   Found {result.output['count']} results:")
        for r in result.output['results']:
            print(f"      - {r['title']}")
    
    # Test with no matching keywords
    result = search({"query": "random unknown topic"})
    print(f"   Unknown query result count: {result.output['count']}")
    
    # Test SendEmailTool
    print("\n2. Testing SendEmailTool...")
    emailer = SendEmailTool()
    
    result = emailer({
        "to": "user@example.com",
        "subject": "Test Email",
        "body": "This is a test email body."
    })
    if result.success:
        print(f"   ✓ {result.output['message']}")
    
    # Test invalid email
    result = emailer({"to": "invalid", "subject": "Test", "body": "Test"})
    print(f"   Invalid email result: {result.error}")
    
    # Test CallApiTool
    print("\n3. Testing CallApiTool...")
    api = CallApiTool()
    
    result = api({
        "url": "https://api.example.com/data",
        "method": "POST",
        "data": {"key": "value"}
    })
    if result.success:
        print(f"   Status: {result.output['status_code']}")
        print(f"   Method: {result.output['method']}")
    
    # Test invalid URL
    result = api({"url": "not-a-url"})
    print(f"   Invalid URL result: {result.error}")
    
    print("\n" + "=" * 60)
    print("✓ Web Tools working correctly!")
    print("=" * 60)
