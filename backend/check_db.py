
import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.chat import Chat, ChatType
from app.models.chat_participant import ChatParticipant
from app.models.agent import Agent

async def check_db():
    async with AsyncSessionLocal() as db:
        # Check chats
        result = await db.execute(select(Chat))
        chats = result.scalars().all()
        print(f"Total chats: {len(chats)}")
        for chat in chats:
            print(f"Chat ID: {chat.id}, Type: {chat.chat_type}, Title: {chat.title}")
            
            # Check participants
            p_result = await db.execute(select(ChatParticipant).where(ChatParticipant.chat_id == chat.id))
            participants = p_result.scalars().all()
            print(f"  Participants: {len(participants)}")
            for p in participants:
                a_result = await db.execute(select(Agent).where(Agent.id == p.agent_id))
                agent = a_result.scalar_one_or_none()
                print(f"    Agent: {agent.name if agent else 'Unknown'} (ID: {p.agent_id})")

if __name__ == "__main__":
    asyncio.run(check_db())
