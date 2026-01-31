"""Message splitter - splits long responses into multiple short messages."""
import re
from typing import List
from app.core.logging import get_logger

logger = get_logger(__name__)


class MessageSplitter:
    """
    Splits long AI responses into multiple short messages.
    Makes conversations feel more natural and human-like.
    """
    
    MAX_MESSAGE_LENGTH = 200  # Characters per message
    
    def split_into_messages(self, response: str) -> List[str]:
        """
        Split response into multiple short messages.
        
        Args:
            response: Full AI response text
            
        Returns:
            List of message strings
        """
        if not response or not response.strip():
            return []
        
        # Clean up the response
        response = response.strip()
        
        # If short enough, return as-is
        if len(response) <= self.MAX_MESSAGE_LENGTH:
            return [response]
        
        # Split into sentences
        sentences = self._split_sentences(response)
        
        # Group sentences into messages
        messages = self._group_sentences(sentences)
        
        logger.debug(f"Split response into {len(messages)} messages")
        
        return messages
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.
        
        Handles:
        - Periods, exclamation marks, question marks
        - Line breaks
        - Preserves emojis and punctuation
        """
        # Split on sentence boundaries
        # This regex splits on . ! ? followed by space or newline
        pattern = r'([.!?]+[\s\n]+|[\n]+)'
        parts = re.split(pattern, text)
        
        sentences = []
        current = ""
        
        for part in parts:
            if re.match(pattern, part):
                # This is a delimiter
                current += part.strip()
                if current:
                    sentences.append(current.strip())
                current = ""
            else:
                current += part
        
        # Add any remaining text
        if current.strip():
            sentences.append(current.strip())
        
        return [s for s in sentences if s]
    
    def _group_sentences(self, sentences: List[str]) -> List[str]:
        """
        Group sentences into messages under MAX_MESSAGE_LENGTH.
        
        Args:
            sentences: List of sentence strings
            
        Returns:
            List of grouped message strings
        """
        messages = []
        current_message = ""
        
        for sentence in sentences:
            # If adding this sentence would exceed limit
            if current_message and len(current_message) + len(sentence) + 1 > self.MAX_MESSAGE_LENGTH:
                # Save current message and start new one
                messages.append(current_message.strip())
                current_message = sentence
            else:
                # Add to current message
                if current_message:
                    current_message += " " + sentence
                else:
                    current_message = sentence
        
        # Add final message
        if current_message.strip():
            messages.append(current_message.strip())
        
        return messages
    
    def should_split(self, response: str) -> bool:
        """
        Determine if response should be split.
        
        Args:
            response: AI response text
            
        Returns:
            True if should split, False otherwise
        """
        return len(response.strip()) > self.MAX_MESSAGE_LENGTH


# Global instance
message_splitter = MessageSplitter()
