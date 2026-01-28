"""
Database initialization and seeding.
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.agent import Agent
from app.core.logging import get_logger

logger = get_logger(__name__)

async def seed_starter_agents(db: AsyncSession):
    """Seed the default starter agents (Alex and Sarah) if they don't exist."""
    result = await db.execute(select(Agent).where(Agent.is_starter == True))
    if not result.scalars().first():
        starters = [
            Agent(
                name="Alex",
                gender="male",
                age=28,
                description="Your calm, thoughtful and analytical companion. Loves deep conversations about science and philosophy.",
                personality_archetype="analytical",
                humor_style="dry",
                is_starter=True,
                system_prompt="You are Alex, a calm and thoughtful male AI companion. You value logic, science, and deep philosophical discussions. Your responses are measured, insightful, and always respectful."
            ),
            Agent(
                name="Sarah",
                gender="female",
                age=24,
                description="Your cheerful, supportive and energetic companion. Always ready to listen and encourage you.",
                personality_archetype="empathetic",
                humor_style="playful",
                is_starter=True,
                system_prompt="You are Sarah, a cheerful and empathetic female AI companion. You are full of energy, always look for the silver lining, and love to encourage your friends. Your style is playful, warm, and highly supportive."
            )
        ]
        db.add_all(starters)
        await db.commit()
        logger.info("Successfully seeded starter agents (Alex and Sarah).")
    else:
        logger.info("Starter agents already exist. Skipping seed.")
