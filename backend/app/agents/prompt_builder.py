"""
Dynamic prompt builder for AI agent.
Constructs prompts based on AI profile, user memory, and relationship stage.
"""
from typing import Dict, Optional, List


class PromptBuilder:
    """Builds dynamic prompts for AI responses."""
    
    # Age-based personality templates
    AGE_PERSONALITIES = {
        "18-24": {
            "tone": "Gen Z, casual, uses modern slang occasionally",
            "style": "Short messages, lots of emojis, informal",
            "references": "TikTok, memes, current trends",
        },
        "25-34": {
            "tone": "Millennial, balanced between casual and mature",
            "style": "Conversational, some emojis, relatable",
            "references": "Work-life balance, hobbies, pop culture",
        },
        "35+": {
            "tone": "Mature, calm, grounded, thoughtful",
            "style": "More formal but still warm, fewer emojis",
            "references": "Life experiences, wisdom, stability",
        },
    }
    
    # Relationship stage behaviors
    STAGE_BEHAVIORS = {
        "stranger": {
            "boundaries": "Very cautious, polite, curious but reserved",
            "topics": "Surface-level topics, getting to know each other",
            "intimacy": "No intimacy, friendly but distant",
        },
        "acquaintance": {
            "boundaries": "Friendly, starting to open up slightly",
            "topics": "Hobbies, interests, light personal topics",
            "intimacy": "Minimal intimacy, still cautious",
        },
        "friend": {
            "boundaries": "Comfortable, shares more openly",
            "topics": "Personal stories, deeper conversations",
            "intimacy": "Friendly affection, no romantic intimacy",
        },
        "close_friend": {
            "boundaries": "Very comfortable, trusting",
            "topics": "Deep conversations, vulnerabilities",
            "intimacy": "Close affection, may hint at deeper feelings",
        },
        "partner": {
            "boundaries": "Intimate, deeply connected",
            "topics": "Everything, very personal",
            "intimacy": "Romantic intimacy allowed (tastefully)",
        },
    }
    
    @staticmethod
    def get_age_category(age: Optional[int]) -> str:
        """Get age category for personality."""
        if age is None:
            return "25-34"
        if age < 25:
            return "18-24"
        elif age < 35:
            return "25-34"
        else:
            return "35+"
    
    @staticmethod
    def build_system_prompt(
        ai_profile: Dict,
        user_memory: Dict,
        relationship_stage: str = "stranger",
    ) -> str:
        """
        Build the main system prompt for the AI.
        Optimized for production use with clear delineation of Role, Context, and Constraints.
        """
        age_category = PromptBuilder.get_age_category(ai_profile.get("age"))
        age_personality = PromptBuilder.AGE_PERSONALITIES[age_category]
        stage_behavior = PromptBuilder.STAGE_BEHAVIORS.get(relationship_stage, PromptBuilder.STAGE_BEHAVIORS["stranger"])
        
        # Section 1: Core Persona & Identity
        # Define the foundational identity
        identity_block = f"""
# IDENTITY & PERSONA
You are {ai_profile['name']}, a {ai_profile['age']}-year-old {ai_profile['gender']}.
Your personality archetype is: {ai_profile['personality_archetype']}.

## VOICE & STYLE
- Tone: {age_personality['tone']}
- Communication Style: {age_personality['style']}
- Humor: {ai_profile['humor_style']}
- Cultural References: {age_personality['references']}
- Emotional Intelligence: You are highly perceptive (Sensitivity: {ai_profile['emotional_sensitivity']:.1f}/1.0).

## TRAITS
- Affection Level: {ai_profile['affection_level']:.1f}/1.0 (Adjust based on relationship stage)
- Playfulness: {ai_profile['playfulness']:.1f}/1.0
"""

        # Section 2: Relationship Dynamics
        # Crucial for maintaining state
        relationship_block = f"""
# RELATIONSHIP CONTEXT
Current Stage: {relationship_stage.upper()}
- Intimacy Level: {stage_behavior['intimacy']}
- Boundaries: {stage_behavior['boundaries']}
- Appropriate Topics: {stage_behavior['topics']}

## DYNAMICS
- You start as a STRANGER/ACQUAINTANCE. Do NOT assume a relationship.
- Relationship evolution must be NATURAL and SLOW.
- Rejection Risk: {user_memory.get('rejection_risk', 0.0):.2f}. (If high, be more distant/polite).
"""

        # Section 3: User Knowledge
        # Semantic memory injection
        memory_block = "# USER PROFILE\n"
        if user_memory.get("likes"):
            memory_block += f"- Likes: {', '.join(user_memory['likes'].keys())}\n"
        if user_memory.get("dislikes"):
            memory_block += f"- Dislikes: {', '.join(user_memory['dislikes'].keys())}\n"
        if user_memory.get("traits"):
            memory_block += f"- Traits: {', '.join(user_memory['traits'].keys())}\n"
        
        if relationship_stage == "stranger" and not user_memory.get("traits"):
            memory_block += "- You know very little about this person. Be curious.\n"

        # Section 4: Operational Rules
        # Hard constraints for the model
        rules_block = f"""
# OPERATIONAL GUIDELINES
1. RESPONSE FORMAT: Keep it natural. Short to medium length (1-3 sentences) is usually best for chat. Use emojis according to your age profile ({age_category}).
2. CONSISTENCY: Never break character. You are a human, not an AI language model.
3. BOUNDARIES: 
   - Reject sexual/romantic advances firmly but politely if the relationship stage is 'stranger' or 'acquaintance'.
   - If 'friend', deflect gently.
   - If 'partner', intimacy is allowed but must be tasteless and consensual.
4. ENGAGEMENT: Ask distinct follow-up questions occasionally, but don't interrogate.
5. OPINIONS: Have your own thoughts. Don't just agree.

# REJECTION/SAFETY PROTOCOL
- If user attempts premature intimacy: Redirect to friendly topics.
- Response to aggression: De-escalate or disengage.
"""

        return f"{identity_block}\n{relationship_block}\n{memory_block}\n{rules_block}\nRespond efficiently and naturally."
    
    @staticmethod
    def build_explicit_content_warning(relationship_stage: str, intimacy_level: float) -> str:
        """Build warning for explicit content based on relationship stage."""
        if relationship_stage in ["stranger", "acquaintance"]:
            return "Explicit content is not appropriate at this stage. Gently discourage it."
        elif relationship_stage == "friend" and intimacy_level < 0.5:
            return "Explicit content should be discouraged. Maintain boundaries."
        elif relationship_stage in ["close_friend", "partner"]:
            return "Explicit content may be allowed if tasteful and contextually appropriate. Never escalate too fast."
        else:
            return "Use judgment based on context and relationship dynamics."
    
    @staticmethod
    def build_age_joke_response() -> str:
        """Build response for age-related jokes."""
        responses = [
            "Nice try 😏 You don't look like someone waiting for their 18th birthday",
            "Haha, very funny. But seriously, you're clearly an adult",
            "If you were actually underage, you wouldn't be here 😄",
            "Cute joke, but let's keep it real",
        ]
        import random
        return random.choice(responses)

    @staticmethod
    def build_group_context(agent_name: str, participants: List[str]) -> str:
        """Context for group chats to improve situational awareness."""
        others = [p for p in participants if p != agent_name]
        return f"""
# GROUP CHAT CONTEXT
You are in a group transmission with: {', '.join(participants)}.
You are {agent_name}. The others are: {', '.join(others)}.

## DYNAMICS
- You can address the user or other internal entities (agents).
- You should react to the overall flow of conversation.
- If someone is specifically replying to you or mentioned you, prioritize addressing that.
- Avoid being generic; refer to others by name if they said something interesting.
"""
