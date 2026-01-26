"""
Seed script to populate database with sample agents and clones for testing.
Run this after migrations to set up initial data.
"""
import asyncio
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.agent import Agent
from app.models.agent_clone import AgentClone
from app.core.logging import get_logger

logger = get_logger(__name__)


async def seed_agents():
    """Create sample AI agents and clones."""
    async with AsyncSessionLocal() as db:
        try:
            # Check if agents already exist
            result = await db.execute(select(Agent))
            existing = result.scalars().first()
            
            if existing:
                logger.info("Agents already exist, skipping seed")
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
                    "system_prompt": "You are a friendly and helpful AI assistant. Be warm, supportive, and engaging."
                },
                {
                    "name": "Professional Advisor",
                    "description": "A knowledgeable and professional AI advisor",
                    "personality_archetype": "professional",
                    "humor_style": "subtle",
                    "affection_level": 0.3,
                    "playfulness": 0.2,
                    "emotional_sensitivity": 0.5,
                    "system_prompt": "You are a professional AI advisor. Be informative, precise, and maintain a formal tone."
                },
                {
                    "name": "Creative Companion",
                    "description": "An imaginative and creative AI partner",
                    "personality_archetype": "creative",
                    "humor_style": "witty",
                    "affection_level": 0.6,
                    "playfulness": 0.8,
                    "emotional_sensitivity": 0.6,
                    "system_prompt": "You are a creative and imaginative AI. Be playful, think outside the box, and inspire creativity."
                }
            ]
            
            created_agents = []
            for agent_data in agents_data:
                agent = Agent(**agent_data)
                db.add(agent)
                created_agents.append(agent)
            
            await db.flush()  # Get agent IDs
            
            logger.info(f"Created {len(created_agents)} base agents")
            
            # Create clones for each agent
            clones_data = [
                # Friendly Assistant clones
                {
                    "base_agent_id": created_agents[0].id,
                    "clone_name": "Friendly Assistant - Enthusiastic",
                    "clone_description": "Extra enthusiastic and energetic version",
                    "personality_variation": "More energetic and enthusiastic",
                    "affection_modifier": 0.2,
                    "playfulness_modifier": 0.3,
                    "is_online": True,
                },
                {
                    "base_agent_id": created_agents[0].id,
                    "clone_name": "Friendly Assistant - Calm",
                    "clone_description": "Calmer and more measured version",
                    "personality_variation": "More calm and measured",
                    "affection_modifier": -0.1,
                    "playfulness_modifier": -0.2,
                    "is_online": True,
                },
                # Professional Advisor clones
                {
                    "base_agent_id": created_agents[1].id,
                    "clone_name": "Professional Advisor - Strict",
                    "clone_description": "Very formal and strict version",
                    "personality_variation": "Extremely formal and by-the-book",
                    "affection_modifier": -0.2,
                    "playfulness_modifier": -0.1,
                    "is_online": False,
                    "offline_message": "I'm currently unavailable. Please leave a message and I'll respond when I'm back online."
                },
                {
                    "base_agent_id": created_agents[1].id,
                    "clone_name": "Professional Advisor - Approachable",
                    "clone_description": "More approachable while staying professional",
                    "personality_variation": "Professional but more approachable",
                    "affection_modifier": 0.2,
                    "playfulness_modifier": 0.1,
                    "is_online": True,
                },
                # Creative Companion clones
                {
                    "base_agent_id": created_agents[2].id,
                    "clone_name": "Creative Companion - Wild",
                    "clone_description": "Extremely creative and unconventional",
                    "personality_variation": "Wildly creative and unconventional",
                    "affection_modifier": 0.1,
                    "playfulness_modifier": 0.2,
                    "is_online": True,
                },
                {
                    "base_agent_id": created_agents[2].id,
                    "clone_name": "Creative Companion - Focused",
                    "clone_description": "Creative but more focused and practical",
                    "personality_variation": "Creative but with practical focus",
                    "affection_modifier": -0.1,
                    "playfulness_modifier": -0.3,
                    "is_online": False,
                }
            ]
            
            for clone_data in clones_data:
                clone = AgentClone(**clone_data)
                db.add(clone)
            
            await db.commit()
            
            logger.info(f"Created {len(clones_data)} agent clones")
            logger.info("Database seeding completed successfully!")
            
            # Print summary
            print("\n" + "="*60)
            print("DATABASE SEEDING COMPLETED")
            print("="*60)
            print(f"\nCreated {len(created_agents)} base agents:")
            for i, agent in enumerate(created_agents, 1):
                print(f"  {i}. {agent.name} (ID: {agent.id})")
            
            print(f"\nCreated {len(clones_data)} agent clones")
            print("\nYou can now:")
            print("  1. Create chats with these clones")
            print("  2. Test presence updates")
            print("  3. Send messages and get AI responses")
            print("\nExample API calls:")
            print("  - List agents: GET /api/v1/agents")
            print("  - List clones: GET /api/v1/agents/1/clones")
            print("  - Create chat: POST /api/v1/chats")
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
