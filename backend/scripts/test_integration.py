#!/usr/bin/env python3
"""
Integration test script for the chat system.
Tests the complete flow: auth → agents → chats → messages → presence.
"""
import asyncio
import httpx
from datetime import datetime

BASE_URL = "http://localhost:8000/api/v1"
TEST_EMAIL = f"test_{datetime.now().timestamp()}@example.com"
TEST_PASSWORD = "SecurePassword123!"


class ChatSystemTester:
    def __init__(self):
        self.client = httpx.AsyncClient(base_url=BASE_URL, timeout=30.0)
        self.token = None
        self.agent_id = None
        self.clone_id = None
        self.chat_id = None
    
    async def run_all_tests(self):
        """Run all integration tests."""
        print("="*60)
        print("CHAT SYSTEM INTEGRATION TESTS")
        print("="*60)
        print()
        
        try:
            await self.test_auth()
            await self.test_agents()
            await self.test_clones()
            await self.test_chats()
            await self.test_messages()
            await self.test_presence()
            
            print()
            print("="*60)
            print("✅ ALL TESTS PASSED!")
            print("="*60)
            print()
            print("Your chat system is working correctly!")
            print(f"Test user: {TEST_EMAIL}")
            print(f"Test chat ID: {self.chat_id}")
            print()
            
        except Exception as e:
            print()
            print("="*60)
            print(f"❌ TEST FAILED: {e}")
            print("="*60)
            raise
        finally:
            await self.client.aclose()
    
    async def test_auth(self):
        """Test user registration and login."""
        print("1. Testing Authentication...")
        
        # Register
        response = await self.client.post("/auth/register", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD,
            "age": 25
        })
        assert response.status_code == 201, f"Registration failed: {response.text}"
        print("   ✓ User registered")
        
        # Login
        response = await self.client.post("/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        self.token = data["access_token"]
        assert self.token, "No token received"
        print("   ✓ User logged in")
        print()
    
    async def test_agents(self):
        """Test agent creation and listing."""
        print("2. Testing AI Agents...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create agent
        response = await self.client.post("/agents", headers=headers, json={
            "name": "Test Agent",
            "description": "A test AI agent",
            "personality_archetype": "friendly",
            "humor_style": "playful",
            "affection_level": 0.7,
            "playfulness": 0.6,
            "emotional_sensitivity": 0.5
        })
        assert response.status_code == 201, f"Agent creation failed: {response.text}"
        data = response.json()
        self.agent_id = data["id"]
        print(f"   ✓ Agent created (ID: {self.agent_id})")
        
        # List agents
        response = await self.client.get("/agents", headers=headers)
        assert response.status_code == 200, f"Agent listing failed: {response.text}"
        agents = response.json()
        assert len(agents) > 0, "No agents found"
        print(f"   ✓ Listed {len(agents)} agents")
        print()
    
    async def test_clones(self):
        """Test clone creation and management."""
        print("3. Testing AI Agent Clones...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create clone
        response = await self.client.post(
            f"/agents/{self.agent_id}/clones",
            headers=headers,
            json={
                "clone_name": "Test Clone",
                "clone_description": "A test clone",
                "personality_variation": "More enthusiastic",
                "affection_modifier": 0.1,
                "playfulness_modifier": 0.2
            }
        )
        assert response.status_code == 201, f"Clone creation failed: {response.text}"
        data = response.json()
        self.clone_id = data["id"]
        assert data["is_online"] == True, "Clone should be online by default"
        print(f"   ✓ Clone created (ID: {self.clone_id})")
        
        # List clones
        response = await self.client.get(
            f"/agents/{self.agent_id}/clones",
            headers=headers
        )
        assert response.status_code == 200, f"Clone listing failed: {response.text}"
        clones = response.json()
        assert len(clones) > 0, "No clones found"
        print(f"   ✓ Listed {len(clones)} clones")
        print()
    
    async def test_chats(self):
        """Test chat creation and listing."""
        print("4. Testing Chats...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Create chat
        response = await self.client.post("/chats", headers=headers, json={
            "chat_type": "direct",
            "participant_clone_ids": [self.clone_id]
        })
        assert response.status_code == 201, f"Chat creation failed: {response.text}"
        data = response.json()
        self.chat_id = data["id"]
        assert data["participant_count"] >= 2, "Chat should have at least 2 participants"
        print(f"   ✓ Chat created (ID: {self.chat_id})")
        
        # List chats
        response = await self.client.get("/chats", headers=headers)
        assert response.status_code == 200, f"Chat listing failed: {response.text}"
        chats = response.json()
        assert len(chats) > 0, "No chats found"
        print(f"   ✓ Listed {len(chats)} chats")
        print()
    
    async def test_messages(self):
        """Test message sending and retrieval."""
        print("5. Testing Messages...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Send message
        response = await self.client.post(
            f"/chats/{self.chat_id}/messages",
            headers=headers,
            json={"content": "Hello, this is a test message!"}
        )
        assert response.status_code == 201, f"Message sending failed: {response.text}"
        data = response.json()
        message_id = data["id"]
        print(f"   ✓ Message sent (ID: {message_id})")
        
        # Wait a bit for AI response
        await asyncio.sleep(2)
        
        # Get messages
        response = await self.client.get(
            f"/chats/{self.chat_id}/messages?page=1&page_size=50",
            headers=headers
        )
        assert response.status_code == 200, f"Message retrieval failed: {response.text}"
        data = response.json()
        messages = data["messages"]
        assert len(messages) > 0, "No messages found"
        print(f"   ✓ Retrieved {len(messages)} messages")
        
        # Check for AI response
        ai_messages = [m for m in messages if m["sender_type"] == "ai_clone"]
        if ai_messages:
            print(f"   ✓ AI clone responded!")
        else:
            print(f"   ⚠ No AI response yet (may be processing)")
        print()
    
    async def test_presence(self):
        """Test presence updates."""
        print("6. Testing Presence System...")
        
        headers = {"Authorization": f"Bearer {self.token}"}
        
        # Set offline
        response = await self.client.patch(
            f"/agents/clones/{self.clone_id}/presence",
            headers=headers,
            json={"is_online": False}
        )
        assert response.status_code == 200, f"Presence update failed: {response.text}"
        data = response.json()
        assert data["is_online"] == False, "Clone should be offline"
        print(f"   ✓ Clone set to offline")
        print(f"   ✓ Last seen: {data['last_seen']}")
        
        # Set online
        response = await self.client.patch(
            f"/agents/clones/{self.clone_id}/presence",
            headers=headers,
            json={"is_online": True}
        )
        assert response.status_code == 200, f"Presence update failed: {response.text}"
        data = response.json()
        assert data["is_online"] == True, "Clone should be online"
        print(f"   ✓ Clone set to online")
        print()


async def main():
    """Run the test suite."""
    tester = ChatSystemTester()
    await tester.run_all_tests()


if __name__ == "__main__":
    print()
    print("Starting integration tests...")
    print("Make sure the backend is running at http://localhost:8000")
    print()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nTests interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
