
import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.models.user_agent import UserAgent

async def check_agents():
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(Agent))
        agents = result.scalars().all()
        print(f"Total agents in DB: {len(agents)}")
        for agent in agents:
            print(f"Agent ID: {agent.id}, Name: {agent.name}, Online: {agent.is_online}")
            
        ua_result = await db.execute(select(UserAgent))
        user_agents = ua_result.scalars().all()
        print(f"Total UserAgents (collections): {len(user_agents)}")
        for ua in user_agents:
            print(f"User ID: {ua.user_id}, Agent ID: {ua.agent_id}")

if __name__ == "__main__":
    asyncio.run(check_agents())
