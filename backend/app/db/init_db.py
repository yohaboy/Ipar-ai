"""
Database initialization and seeding.
"""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.agent import Agent, GroupPersonalityType
from app.prompts.group.agent_personalities import GROUP_AGENT_CONFIGS
from app.core.logging import get_logger

logger = get_logger(__name__)

async def seed_starter_agents(db: AsyncSession):
    """Seed the default group agents if they don't exist."""
    # Check if we have any group agents
    result = await db.execute(select(Agent).where(Agent.is_group_agent == True))
    existing_agents = result.scalars().all()
    
    if not existing_agents:
        logger.info("Seeding group agents...")
        
        agents_to_add = []
        
        # Create agents from configs
        for personality_type, config in GROUP_AGENT_CONFIGS.items():
            # Map string personality type to enum
            enum_type = GroupPersonalityType[personality_type.upper()]
            
            traits = config.get("traits", {})
            
            agent = Agent(
                name=config["name"],
                gender=config["gender"],
                age=config["age"],
                description=config["description"],
                
                # Agent Type
                is_personal_agent=False,
                is_group_agent=True,
                group_personality_type=enum_type,
                
                # Traits
                affection_level=traits.get("empathy", 0.5), # approx mapping
                playfulness=traits.get("playfulness", 0.5),
                emotional_sensitivity=traits.get("empathy", 0.5),
                humor_level=traits.get("playfulness", 0.5),
                attachment_level=0.5, # default
                
                # Other required fields
                personality_archetype=personality_type,
                humor_style="witty" if personality_type == "playful" else "normal",
                communication_pace="fast" if personality_type == "playful" else "moderate",
                is_online=True
            )
            agents_to_add.append(agent)
            
        db.add_all(agents_to_add)
        await db.commit()
        logger.info(f"Successfully seeded {len(agents_to_add)} group agents.")
    else:
        logger.info(f"Group agents already exist ({len(existing_agents)} found). Skipping seed.")
