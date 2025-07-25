#!/usr/bin/env python
"""
Simple HTTP test for the shared-with-me API endpoint.
Run this after starting the Django server to test the endpoint.
"""

import requests
import json

def test_shared_with_me_api():
    """Test the shared-with-me API endpoint"""
    
    base_url = "http://127.0.0.1:8000"
    api_url = f"{base_url}/api/documents/shared-with-me/"
    
    print("Testing Shared-With-Me API")
    print(f"URL: {api_url}")
    
    # Test query parameters
    test_params = [
        {},  # No parameters
        {"page": 1, "page_size": 10},  # Pagination
        {"permission": "edit"},  # Filter by permission
        {"search": "test"},  # Search
        {"sort": "title"},  # Sort by title
        {"owner": "example.com"},  # Filter by owner
    ]
    
    for i, params in enumerate(test_params, 1):
        print(f"\nTest {i}: {params}")
        
        try:
            response = requests.get(api_url, params=params)
            
            print(f"  Status: {response.status_code}")
            print(f"  Headers: {dict(response.headers)}")
            
            try:
                response_data = response.json()
                print(f"  Response keys: {list(response_data.keys()) if isinstance(response_data, dict) else 'List response'}")
                
                # If it's a paginated response, show pagination info
                if isinstance(response_data, dict) and 'results' in response_data:
                    print(f"  Count: {response_data.get('count', 'N/A')}")
                    print(f"  Results: {len(response_data.get('results', []))}")
                elif isinstance(response_data, list):
                    print(f"  Results: {len(response_data)}")
                    
            except json.JSONDecodeError:
                print(f"  Response Text: {response.text[:200]}...")
                
        except requests.exceptions.ConnectionError:
            print("  ERROR: Could not connect to server. Make sure Django server is running on port 8000")
            break
        except Exception as e:
            print(f"  ERROR: {e}")

    print("\nHTTP tests completed!")

if __name__ == "__main__":
    test_shared_with_me_api()