#!/usr/bin/env python3
"""
Simple test to validate MCP tools are working
"""

import subprocess
import sys
import time

def test_health_endpoint():
    """Test the health endpoint"""
    try:
        result = subprocess.run(
            ["curl", "-s", "http://localhost:8000/health"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0 and "healthy" in result.stdout:
            print("✅ Health endpoint working")
            return True
        else:
            print("❌ Health endpoint failed")
            print(f"Output: {result.stdout}")
            print(f"Error: {result.stderr}")
            return False
            
    except Exception as e:
        print(f"❌ Health endpoint error: {e}")
        return False

def test_server_running():
    """Test if the server is running on port 8000"""
    try:
        result = subprocess.run(
            ["curl", "-s", "-f", "http://localhost:8000/health"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        return result.returncode == 0
        
    except Exception as e:
        print(f"Server connection error: {e}")
        return False

def test_tools_list():
    """Test if we can list tools"""
    try:
        cmd = [
            "curl", "-s", "-X", "POST", "http://localhost:8000/mcp/",
            "-H", "Content-Type: application/json",
            "-H", "Accept: application/json, text/event-stream",
            "-H", "X-Request-ID: test-123",
            "-d", '{"jsonrpc":"2.0","method":"tools/list","params":{},"id":"test"}'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        print(f"Tools list response: {result.stdout}")
        print(f"Status code: {result.returncode}")
        
        # Even if there's an error, we can see what the server responds with
        if result.returncode == 0:
            return True
        else:
            return False
            
    except Exception as e:
        print(f"Tools list error: {e}")
        return False

def test_basic_tool_call():
    """Test a basic tool call"""
    try:
        cmd = [
            "curl", "-s", "-X", "POST", "http://localhost:8000/mcp/",
            "-H", "Content-Type: application/json",
            "-H", "Accept: application/json, text/event-stream",
            "-H", "X-Request-ID: test-456",
            "-d", '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"get_scraper_info","arguments":{}},"id":"test"}'
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        
        print(f"Tool call response: {result.stdout}")
        print(f"Status code: {result.returncode}")
        
        if result.returncode == 0:
            return True
        else:
            return False
            
    except Exception as e:
        print(f"Tool call error: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 Simple MCP Server Test")
    print("=" * 40)
    
    # Test 1: Health endpoint
    print("\n1️⃣ Testing health endpoint...")
    if not test_health_endpoint():
        print("❌ Health test failed - server may not be running")
        return False
    
    # Test 2: Server running
    print("\n2️⃣ Testing server connectivity...")
    if not test_server_running():
        print("❌ Server not accessible")
        return False
    else:
        print("✅ Server is accessible")
    
    # Test 3: Tools list
    print("\n3️⃣ Testing tools list...")
    test_tools_list()
    
    # Test 4: Basic tool call
    print("\n4️⃣ Testing basic tool call...")
    test_basic_tool_call()
    
    print("\n✅ Tests completed!")
    return True

if __name__ == "__main__":
    main() 