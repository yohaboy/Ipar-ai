from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.agent import Agent, GroupPersonalityType
from app.prompts.group import GROUP_AGENT_CONFIGS
from app.core.logging import get_logger

logger = get_logger(__name__)

async def seed_starter_agents(db: AsyncSession):
    logger.info("Checking for group agent templates...")
    
    for personality_type, config in GROUP_AGENT_CONFIGS.items():
        # Check if agent with this name already exists as a template
        result = await db.execute(
            select(Agent).where(Agent.name == config["name"], Agent.is_group_agent == True)
        )
        existing = result.scalar_one_or_none()
        
        if not existing:
            logger.info(f"Seeding agent template: {config['name']} ({personality_type})")
            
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
                affection_level=traits.get("empathy", 0.5),
                playfulness=traits.get("playfulness", 0.5),
                emotional_sensitivity=traits.get("empathy", 0.5),
                humor_level=traits.get("playfulness", 0.5),
                attachment_level=0.5,
                
                # Other required fields
                personality_archetype=personality_type,
                humor_style="witty" if personality_type == "playful" else "normal",
                communication_pace="fast" if personality_type == "playful" else "moderate",
                is_online=True
            )
            db.add(agent)
            
    await db.commit()
    logger.info("Agent template check/seed complete.")
