"""
Relationship evolution engine.
Manages intimacy progression, trust/aggression tracking, and rejection logic.
"""
from typing import Dict
import random


class RelationshipEngine:
    """Handles relationship evolution and rejection logic."""
    
    # Relationship stage thresholds
    STAGE_THRESHOLDS = {
        "stranger": 0.0,
        "acquaintance": 0.2,
        "friend": 0.4,
        "close_friend": 0.6,
        "partner": 0.8,
    }
    
    # Base rejection probability (low but not extremely low)
    BASE_REJECTION_PROBABILITY = 0.15
    
    @staticmethod
    def calculate_intimacy_delta(
        message_content: str,
        current_intimacy: float,
        trust_score: float,
        aggression_score: float,
    ) -> float:
        """
        Calculate intimacy level change based on message.
        Intimacy grows slowly and naturally.
        """
        # Base growth is very small (realistic slow progression)
        base_delta = 0.005
        
        # Positive indicators increase intimacy
        positive_keywords = ["thank", "appreciate", "love", "like", "enjoy", "happy", "great", "wonderful"]
        negative_keywords = ["hate", "stupid", "idiot", "shut up", "annoying", "boring"]
        
        message_lower = message_content.lower()
        
        # Check for positive sentiment
        positive_count = sum(1 for word in positive_keywords if word in message_lower)
        negative_count = sum(1 for word in negative_keywords if word in message_lower)
        
        # Adjust delta based on sentiment
        delta = base_delta
        delta += positive_count * 0.01
        delta -= negative_count * 0.02
        
        # Trust amplifies positive growth
        if trust_score > 0.5:
            delta *= (1 + trust_score * 0.3)
        
        # Aggression reduces intimacy growth
        if aggression_score > 0.3:
            delta *= (1 - aggression_score * 0.5)
        
        # Diminishing returns at higher intimacy levels
        if current_intimacy > 0.5:
            delta *= 0.7
        if current_intimacy > 0.7:
            delta *= 0.5
        
        # Cap the delta
        delta = max(-0.05, min(0.03, delta))
        
        return delta
    
    @staticmethod
    def calculate_trust_delta(
        message_content: str,
        current_trust: float,
        intimacy_level: float,
    ) -> float:
        """Calculate trust score change."""
        # Trust grows with consistent positive interaction
        base_delta = 0.003
        
        # Sharing personal info increases trust
        trust_indicators = ["i feel", "i think", "honestly", "to be honest", "my", "me"]
        message_lower = message_content.lower()
        
        trust_count = sum(1 for phrase in trust_indicators if phrase in message_lower)
        delta = base_delta + trust_count * 0.008
        
        # Trust grows faster at higher intimacy
        if intimacy_level > 0.4:
            delta *= 1.5
        
        # Diminishing returns
        if current_trust > 0.6:
            delta *= 0.6
        
        return min(0.02, delta)
    
    @staticmethod
    def calculate_aggression_delta(message_content: str) -> float:
        """Calculate aggression score change."""
        aggressive_keywords = [
            "fuck", "shit", "bitch", "stupid", "idiot", "hate", "shut up",
            "annoying", "boring", "ugly", "dumb", "kill", "die"
        ]
        
        message_lower = message_content.lower()
        aggression_count = sum(1 for word in aggressive_keywords if word in message_lower)
        
        if aggression_count > 0:
            return min(0.1, aggression_count * 0.03)
        
        # Aggression slowly decays with positive interaction
        return -0.002
    
    @staticmethod
    def calculate_rejection_risk(
        intimacy_level: float,
        trust_score: float,
        aggression_score: float,
        relationship_stage: str,
    ) -> float:
        """
        Calculate rejection probability.
        Low but not extremely low, increases with aggression.
        """
        base_risk = RelationshipEngine.BASE_REJECTION_PROBABILITY
        
        # Aggression significantly increases rejection risk
        if aggression_score > 0.3:
            base_risk += aggression_score * 0.4
        
        # Low trust increases risk
        if trust_score < 0.3:
            base_risk += 0.1
        
        # Premature intimacy attempts increase risk
        if relationship_stage == "stranger" and intimacy_level > 0.3:
            base_risk += 0.15
        
        # High intimacy and trust reduce risk
        if intimacy_level > 0.6 and trust_score > 0.6:
            base_risk *= 0.3
        
        return min(0.8, max(0.05, base_risk))
    
    @staticmethod
    def get_relationship_stage(intimacy_level: float) -> str:
        """Determine relationship stage based on intimacy level."""
        for stage in reversed(list(RelationshipEngine.STAGE_THRESHOLDS.keys())):
            if intimacy_level >= RelationshipEngine.STAGE_THRESHOLDS[stage]:
                return stage
        return "stranger"
    
    @staticmethod
    def should_reject(rejection_risk: float) -> bool:
        """Determine if AI should reject user (probabilistic)."""
        return random.random() < rejection_risk * 0.1  # Scaled down for gradual rejection
    
    @staticmethod
    def update_relationship_metrics(
        message_content: str,
        current_metrics: Dict[str, float],
    ) -> Dict[str, float]:
        """
        Update all relationship metrics based on user message.
        Returns updated metrics.
        """
        intimacy_delta = RelationshipEngine.calculate_intimacy_delta(
            message_content,
            current_metrics["intimacy_level"],
            current_metrics["trust_score"],
            current_metrics["aggression_score"],
        )
        
        trust_delta = RelationshipEngine.calculate_trust_delta(
            message_content,
            current_metrics["trust_score"],
            current_metrics["intimacy_level"],
        )
        
        aggression_delta = RelationshipEngine.calculate_aggression_delta(message_content)
        
        # Update metrics
        new_intimacy = max(0.0, min(1.0, current_metrics["intimacy_level"] + intimacy_delta))
        new_trust = max(0.0, min(1.0, current_metrics["trust_score"] + trust_delta))
        new_aggression = max(0.0, min(1.0, current_metrics["aggression_score"] + aggression_delta))
        
        # Determine new stage
        new_stage = RelationshipEngine.get_relationship_stage(new_intimacy)
        
        # Calculate rejection risk
        new_rejection_risk = RelationshipEngine.calculate_rejection_risk(
            new_intimacy,
            new_trust,
            new_aggression,
            new_stage,
        )
        
        return {
            "intimacy_level": new_intimacy,
            "trust_score": new_trust,
            "aggression_score": new_aggression,
            "rejection_risk": new_rejection_risk,
            "relationship_stage": new_stage,
        }
