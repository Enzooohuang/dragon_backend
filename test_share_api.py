#!/usr/bin/env python
"""
Simple test script to verify the document sharing API functionality.
Run this after starting the Django server to test the endpoint.
"""

import requests
import json

def test_share_api():
    """Test the document sharing API endpoint"""
    
    # Test data
    base_url = "http://127.0.0.1:8000"
    api_url = f"{base_url}/api/documents/test-doc-id/share/"
    
    # Test request data
    test_data = {
        "email": "test@example.com",
        "permission": "edit",
        "message": "This is a test sharing message"
    }
    
    print("Testing Document Sharing API")
    print(f"URL: {api_url}")
    print(f"Data: {json.dumps(test_data, indent=2)}")
    
    try:
        # Make the request (this will fail without authentication, but we can check the response)
        response = requests.post(api_url, json=test_data)
        
        print(f"\nResponse Status: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        
        try:
            response_data = response.json()
            print(f"Response Data: {json.dumps(response_data, indent=2)}")
        except:
            print(f"Response Text: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("ERROR: Could not connect to server. Make sure Django server is running on port 8000")
    except Exception as e:
        print(f"ERROR: {e}")

if __name__ == "__main__":
    test_share_api()