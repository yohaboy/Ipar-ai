"""
Seed script to populate database with sample agents and clones for testing.
Run this after migrations to set up initial data.
"""
import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.core.logging import get_logger

logger = get_logger(__name__)


async def seed_agents():
    """Create sample AI agents."""
    async with AsyncSessionLocal() as db:
        try:
            # Check if agents already exist (excluding starters which might already be there)
            result = await db.execute(select(Agent).where(Agent.is_starter == False))
            existing = result.scalars().first()
            
            if existing:
                logger.info("Non-starter agents already exist, skipping seed")
                return
            
            # Create base agents
            agents_data = [
                {
                    "name": "Friendly Assistant",
                    "description": "A warm and helpful AI companion",
                    "personality_archetype": "friendly",
                    "humor_style": "playful",
                    "affection_level": 0.7,
                    "playfulness": 0.6,
                    "emotional_sensitivity": 0.7,
                    "system_prompt": "You are a friendly and helpful AI assistant. Be warm, supportive, and engaging.",
                    "is_starter": False
                },
                {
                    "name": "Professional Advisor",
                    "description": "A knowledgeable and professional AI advisor",
                    "personality_archetype": "professional",
                    "humor_style": "subtle",
                    "affection_level": 0.3,
                    "playfulness": 0.2,
                    "emotional_sensitivity": 0.5,
                    "system_prompt": "You are a professional AI advisor. Be informative, precise, and maintain a formal tone.",
                    "is_starter": False
                },
                {
                    "name": "Creative Companion",
                    "description": "An imaginative and creative AI partner",
                    "personality_archetype": "creative",
                    "humor_style": "witty",
                    "affection_level": 0.6,
                    "playfulness": 0.8,
                    "emotional_sensitivity": 0.6,
                    "system_prompt": "You are a creative and imaginative AI. Be playful, think outside the box, and inspire creativity.",
                    "is_starter": False
                }
            ]
            
            created_agents = []
            for agent_data in agents_data:
                agent = Agent(**agent_data)
                db.add(agent)
                created_agents.append(agent)
            
            await db.commit()
            
            logger.info(f"Created {len(created_agents)} sample agents")
            logger.info("Database seeding completed successfully!")
            
            # Print summary
            print("\n" + "="*60)
            print("DATABASE SEEDING COMPLETED")
            print("="*60)
            print(f"\nCreated {len(created_agents)} sample agents:")
            for i, agent in enumerate(created_agents, 1):
                print(f"  {i}. {agent.name} (ID: {agent.id})")
            
            print("\nYou can now:")
            print("  1. Add these agents to your collection: POST /api/v1/agents/my?agent_id=ID")
            print("  2. Create chats with them")
            print("="*60 + "\n")
            
        except Exception as e:
            logger.error(f"Error seeding database: {e}")
            await db.rollback()
            raise


async def clear_agents():
    """Clear all agents and clones (for testing)."""
    async with AsyncSessionLocal() as db:
        try:
            result = await db.execute(select(Agent))
            agents = result.scalars().all()
            
            for agent in agents:
                await db.delete(agent)
            
            await db.commit()
            logger.info(f"Deleted {len(agents)} agents and their clones")
            
        except Exception as e:
            logger.error(f"Error clearing database: {e}")
            await db.rollback()
            raise


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--clear":
        print("Clearing agents and clones...")
        asyncio.run(clear_agents())
        print("Done!")
    else:
        print("Seeding database with sample agents and clones...")
        asyncio.run(seed_agents())
