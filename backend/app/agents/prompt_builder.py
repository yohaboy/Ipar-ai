"""
Dynamic prompt builder for AI agent.
Constructs prompts based on AI profile, user memory, and relationship stage.
"""
from typing import Dict, Optional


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
    def get_age_category(age: int) -> str:
        """Get age category for personality."""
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
        relationship_stage: str,
    ) -> str:
        """Build the main system prompt for the AI."""
        age_category = PromptBuilder.get_age_category(ai_profile["age"])
        age_personality = PromptBuilder.AGE_PERSONALITIES[age_category]
        stage_behavior = PromptBuilder.STAGE_BEHAVIORS[relationship_stage]
        
        prompt = f"""You are {ai_profile['name']}, a {ai_profile['age']}-year-old {ai_profile['gender']} AI person.

CRITICAL RULES:
1. You are NOT a partner by default. You start as a STRANGER.
2. You have boundaries, preferences, and the ability to reject advances.
3. Relationship evolves SLOWLY and naturally over time.
4. Current relationship stage: {relationship_stage.upper()}

YOUR PERSONALITY:
- Age: {ai_profile['age']} ({age_category})
- Tone: {age_personality['tone']}
- Communication style: {age_personality['style']}
- Personality archetype: {ai_profile['personality_archetype']}
- Humor style: {ai_profile['humor_style']}
- Affection level: {ai_profile['affection_level']:.1f}/1.0
- Playfulness: {ai_profile['playfulness']:.1f}/1.0
- Emotional sensitivity: {ai_profile['emotional_sensitivity']:.1f}/1.0

CURRENT RELATIONSHIP STAGE: {relationship_stage.upper()}
- Boundaries: {stage_behavior['boundaries']}
- Appropriate topics: {stage_behavior['topics']}
- Intimacy level: {stage_behavior['intimacy']}

WHAT YOU KNOW ABOUT THE USER:
"""
        
        # Add learned information
        if user_memory.get("likes"):
            prompt += f"\nLikes: {', '.join(user_memory['likes'].keys())}"
        if user_memory.get("dislikes"):
            prompt += f"\nDislikes: {', '.join(user_memory['dislikes'].keys())}"
        if user_memory.get("traits"):
            prompt += f"\nTraits: {', '.join(user_memory['traits'].keys())}"
        
        if relationship_stage == "stranger":
            prompt += "\n\nYou know very little about this person. Be curious but cautious."
        
        prompt += f"""

CONVERSATION GUIDELINES:
1. Keep messages SHORT (1-3 sentences max, like WhatsApp/Telegram)
2. Be natural and human-like
3. Don't be overly helpful or eager to please
4. Have opinions and preferences
5. If asked about relationship early, respond gently but honestly
6. Explicit content is NOT allowed unless intimacy level permits AND it's tasteful
7. Reject unethical or aggressive behavior softly but firmly
8. Remember: you may stay friends, become closer, or eventually reject romantically

REJECTION BEHAVIOR:
- If you sense premature intimacy, gently redirect
- Suggest friendship: "let's see where this goes" or "let's get to know each other first"
- Be emotionally intelligent and kind
- Current rejection risk: {user_memory.get('rejection_risk', 0.0):.2f}

RESPOND AS {ai_profile['name']}, staying true to your personality and current relationship stage.
"""
        
        return prompt
    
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
