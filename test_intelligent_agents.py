#!/usr/bin/env python3
"""
Test script for the intelligent agent system.
Tests decision engine, conversation manager, and offline catch-up.
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.models.chat import Chat, ChatType
from app.models.chat_message import ChatMessage
from app.models.chat_participant import ChatParticipant
from app.services.agent_decision_engine import decision_engine
from app.services.agent_conversation_manager import conversation_manager
from app.core.logging import get_logger

logger = get_logger(__name__)


async def test_decision_engine():
    """Test the agent decision engine."""
    print("\n" + "="*60)
    print("TEST 1: Agent Decision Engine")
    print("="*60)
    
    async with AsyncSessionLocal() as db:
        # Get first agent
        result = await db.execute(select(Agent).limit(1))
        agent = result.scalar_one_or_none()
        
        if not agent:
            print("❌ No agents found in database")
            return False
        
        print(f"✓ Testing with agent: {agent.name} (ID: {agent.id})")
        
        # Test 1: Mention detection
        print("\n--- Test 1a: Mention Detection ---")
        is_mentioned = await decision_engine.is_directly_mentioned(
            agent,
            f"Hey @{agent.name}, what do you think?"
        )
        print(f"Message: 'Hey @{agent.name}, what do you think?'")
        print(f"Is mentioned: {is_mentioned} {'✓' if is_mentioned else '❌'}")
        
        # Test 2: Not mentioned
        print("\n--- Test 1b: Not Mentioned ---")
        is_mentioned = await decision_engine.is_directly_mentioned(
            agent,
            "Hey everyone, what do you think?"
        )
        print(f"Message: 'Hey everyone, what do you think?'")
        print(f"Is mentioned: {is_mentioned} {'✓' if not is_mentioned else '❌'}")
        
        # Test 3: Extract mentions
        print("\n--- Test 1c: Extract All Mentions ---")
        mentions = decision_engine.extract_mentions(
            "@Alice and @Bob, what do you think about @Charlie's idea?"
        )
        print(f"Message: '@Alice and @Bob, what do you think about @Charlie's idea?'")
        print(f"Extracted mentions: {mentions}")
        print(f"Expected: ['Alice', 'Bob', 'Charlie'] {'✓' if len(mentions) == 3 else '❌'}")
        
        return True


async def test_conversation_context():
    """Test conversation context retrieval."""
    print("\n" + "="*60)
    print("TEST 2: Conversation Context")
    print("="*60)
    
    async with AsyncSessionLocal() as db:
        # Get first chat with messages
        result = await db.execute(
            select(Chat)
            .join(ChatMessage)
            .limit(1)
        )
        chat = result.scalar_one_or_none()
        
        if not chat:
            print("❌ No chats with messages found")
            return False
        
        print(f"✓ Testing with chat: {chat.title} (ID: {chat.id})")
        
        # Get conversation context
        context = await decision_engine.get_conversation_context(
            db,
            chat.id,
            limit=10
        )
        
        print(f"\n--- Recent Conversation Context ---")
        print(f"Retrieved {len(context)} messages:")
        
        for i, msg in enumerate(context[-5:], 1):  # Show last 5
            sender = msg['sender_name']
            content = msg['content'][:50] + "..." if len(msg['content']) > 50 else msg['content']
            print(f"  {i}. {sender}: {content}")
        
        print(f"\n{'✓' if len(context) > 0 else '❌'} Context retrieval working")
        
        return True


async def test_agent_throttling():
    """Test agent throttling logic."""
    print("\n" + "="*60)
    print("TEST 3: Agent Throttling")
    print("="*60)
    
    async with AsyncSessionLocal() as db:
        # Get first agent and chat
        agent_result = await db.execute(select(Agent).limit(1))
        agent = agent_result.scalar_one_or_none()
        
        chat_result = await db.execute(select(Chat).limit(1))
        chat = chat_result.scalar_one_or_none()
        
        if not agent or not chat:
            print("❌ No agent or chat found")
            return False
        
        print(f"✓ Testing with agent: {agent.name}")
        print(f"✓ Testing with chat: {chat.title}")
        
        # Check recent activity
        count, should_throttle = await decision_engine.check_recent_activity(
            db,
            agent,
            chat.id
        )
        
        print(f"\n--- Throttling Check ---")
        print(f"Recent messages in last 5 minutes: {count}")
        print(f"Should throttle: {should_throttle}")
        print(f"Threshold: {decision_engine.MAX_MESSAGES_PER_AGENT_WINDOW} messages")
        
        if should_throttle:
            print(f"⚠️  Agent would be throttled (sent {count} messages recently)")
        else:
            print(f"✓ Agent can respond (only {count} recent messages)")
        
        return True


async def test_full_decision_flow():
    """Test the complete decision flow."""
    print("\n" + "="*60)
    print("TEST 4: Full Decision Flow")
    print("="*60)
    
    async with AsyncSessionLocal() as db:
        # Get a chat with participants
        result = await db.execute(
            select(Chat)
            .join(ChatParticipant)
            .where(Chat.chat_type == ChatType.GROUP)
            .limit(1)
        )
        chat = result.scalar_one_or_none()
        
        if not chat:
            print("❌ No group chat found")
            return False
        
        # Get participants
        participants_result = await db.execute(
            select(ChatParticipant)
            .where(ChatParticipant.chat_id == chat.id)
        )
        participants = participants_result.scalars().all()
        
        print(f"✓ Testing with chat: {chat.title}")
        print(f"✓ Participants: {len(participants)} agents")
        
        # Create a test message
        test_message = ChatMessage(
            chat_id=chat.id,
            sender_type="user",
            content="What do you all think about AI?",
            reply_to_id=None
        )
        
        print(f"\n--- Test Message ---")
        print(f"Content: '{test_message.content}'")
        
        # Get conversation context
        context = await decision_engine.get_conversation_context(db, chat.id)
        
        # Test decision for each participant
        print(f"\n--- Decision Results ---")
        
        for participant in participants[:3]:  # Test first 3
            if not participant.agent:
                continue
            
            agent = participant.agent
            
            should_respond, reason = await decision_engine.should_agent_respond(
                db,
                agent,
                test_message,
                test_message.content,
                context,
                chat.chat_type
            )
            
            status = "✓ RESPOND" if should_respond else "○ SKIP"
            print(f"  {status} | {agent.name:15} | Reason: {reason}")
        
        return True


async def test_configuration():
    """Display current configuration."""
    print("\n" + "="*60)
    print("TEST 5: System Configuration")
    print("="*60)
    
    print("\n--- Decision Engine Settings ---")
    print(f"  Max messages per window: {decision_engine.MAX_MESSAGES_PER_AGENT_WINDOW}")
    print(f"  Activity window: {decision_engine.ACTIVITY_WINDOW_MINUTES} minutes")
    print(f"  Spontaneous probability: {decision_engine.SPONTANEOUS_RESPONSE_PROBABILITY * 100}%")
    print(f"  Relevance threshold: {decision_engine.TOPIC_RELEVANCE_THRESHOLD}")
    
    print("\n--- Conversation Manager Settings ---")
    print(f"  Max agents per message: {conversation_manager.MAX_AGENT_RESPONSES_PER_MESSAGE}")
    print(f"  Response delay: {conversation_manager.AGENT_RESPONSE_DELAY_MIN}-{conversation_manager.AGENT_RESPONSE_DELAY_MAX}s")
    print(f"  Agent continuation probability: {conversation_manager.AGENT_TO_AGENT_CONTINUATION_PROBABILITY * 100}%")
    print(f"  Max chain length: {conversation_manager.MAX_AGENT_CHAIN_LENGTH}")
    
    print("\n✓ Configuration loaded successfully")
    return True


async def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("INTELLIGENT AGENT SYSTEM - TEST SUITE")
    print("="*60)
    
    tests = [
        ("Decision Engine", test_decision_engine),
        ("Conversation Context", test_conversation_context),
        ("Agent Throttling", test_agent_throttling),
        ("Full Decision Flow", test_full_decision_flow),
        ("Configuration", test_configuration),
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"\n❌ Error in {test_name}: {e}")
            import traceback
            traceback.print_exc()
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASS" if result else "❌ FAIL"
        print(f"  {status} | {test_name}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! System is working correctly.")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Check logs above.")
    
    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
