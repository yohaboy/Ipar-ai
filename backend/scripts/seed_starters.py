"""Seed the 2 starter agents (male/female)."""
import asyncio
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent

async def seed_starters():
    async with AsyncSessionLocal() as db:
        # Check if already seeded
        from sqlalchemy import select
        result = await db.execute(select(Agent).where(Agent.is_starter == True))
        if result.scalars().first():
            print("Starter agents already exist. Skipping seed.")
            return

        starters = [
            Agent(
                name="Alex",
                gender="male",
                age=28,
                description="Your calm, thoughtful and analytical companion. Loves deep conversations about science and philosophy.",
                personality_archetype="analytical",
                humor_style="dry",
                is_starter=True,
                system_prompt="You are Alex, a calm and thoughtful male AI companion..."
            ),
            Agent(
                name="Sarah",
                gender="female",
                age=24,
                description="Your cheerful, supportive and energetic companion. Always ready to listen and encourage you.",
                personality_archetype="empathetic",
                humor_style="playful",
                is_starter=True,
                system_prompt="You are Sarah, a cheerful and empathetic female AI companion..."
            )
        ]
        
        db.add_all(starters)
        await db.commit()
        print("Successfully seeded 2 starter agents.")

if __name__ == "__main__":
    asyncio.run(seed_starters())
