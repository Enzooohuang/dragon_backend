#!/usr/bin/env python3
"""
Simple WebSocket test client for Yjs WebSocket connection
"""
import asyncio
import websockets
import json

async def test_websocket():
    uri = "ws://127.0.0.1:8000/ws/yjs/test-document/"
    
    try:
        print(f"Connecting to {uri}...")
        async with websockets.connect(uri) as websocket:
            print("✅ Connected successfully!")
            
            # Send a test JSON message
            test_message = {
                "type": "test",
                "message": "Hello from Python client",
                "timestamp": "2025-07-24T15:19:00Z"
            }
            
            await websocket.send(json.dumps(test_message))
            print("📤 Sent test message")
            
            # Send binary data (simulate Yjs update)
            binary_data = b'\x01\x02\x03\x04\x05'
            await websocket.send(binary_data)
            print("📤 Sent binary data")
            
            # Wait for potential responses
            try:
                response = await asyncio.wait_for(websocket.recv(), timeout=2.0)
                print(f"📨 Received: {response}")
            except asyncio.TimeoutError:
                print("⏰ No response received (timeout)")
            
            print("✅ Test completed successfully!")
            
    except Exception as e:
        print(f"❌ Connection failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_websocket())