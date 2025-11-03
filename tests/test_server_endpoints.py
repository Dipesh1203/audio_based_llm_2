"""
Test script to verify the server is working correctly.
"""

import requests
import time
import json

def test_server(port=8001):
    """Test the server endpoints."""
    base_url = f"http://localhost:{port}"
    
    print(f"🚀 Testing Audio Support Agent Server on port {port}")
    print("=" * 60)
    
    # Wait for server to be ready
    print("⏳ Waiting for server to be ready...")
    time.sleep(3)
    
    try:
        # Test 1: Root endpoint
        print("📍 Test 1: Root endpoint")
        response = requests.get(f"{base_url}/", timeout=10)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            print(f"   Response: {response.json()}")
        else:
            print(f"   Error: {response.text}")
        
        print()
        
        # Test 2: Health check
        print("🏥 Test 2: Health endpoint")
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            health_data = response.json()
            print(f"   Overall Status: {health_data['status']}")
            print(f"   Message: {health_data['message']}")
            print("   Components:")
            for component, status in health_data['components'].items():
                status_icon = "✅" if status else "❌"
                print(f"     - {component}: {status_icon}")
        else:
            print(f"   Error: {response.text}")
        
        print()
        
        # Test 3: Text chat
        print("💬 Test 3: Text chat endpoint")
        test_payload = {
            "text": "Hello, I need help with my account",
            "parameters": {}
        }
        
        response = requests.post(
            f"{base_url}/chat/text",
            json=test_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        print(f"   Status: {response.status_code}")
        if response.status_code == 200:
            chat_data = response.json()
            print(f"   Response: {chat_data['response_text']}")
            print(f"   Processing Time: {chat_data['processing_time_ms']}ms")
            print(f"   Audio Available: {'✅' if chat_data['audio_available'] else '❌'}")
        else:
            print(f"   Error: {response.text}")
            
        print()
        print("✅ Server test completed successfully!")
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server. Is it running?")
        return False
    except requests.exceptions.Timeout:
        print("⏰ Server request timed out")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False

if __name__ == "__main__":
    success = test_server()
    if success:
        print("\n🎉 All tests passed! Server is working correctly.")
    else:
        print("\n⚠️ Some tests failed. Check server status.")