"""Deterministic stub LLM adapter for testing."""
import re
from typing import Any, Dict, List, Optional

from .adapter import LLMAdapter


class StubAdapter(LLMAdapter):
    """
    Deterministic LLM adapter that returns predefined responses based on query patterns.
    Used for testing to ensure consistent, repeatable results.
    """
    
    def __init__(self):
        """Initialize with predefined response templates."""
        self._templates = {
            # Temporal queries
            r"when.*alleged.*offense.*occur": "The alleged offense occurred on March 4, 2024 at 1:43 AM.",
            r"when.*offense.*occur": "The alleged offense occurred on March 4, 2024 at 1:43 AM.",
            r"when.*charging.*filed": "The charging document was filed on March 9, 2024.",
            r"when.*letter.*sent": "The letter was sent on April 2, 2024.",
            r"when.*document.*filed": "The document was filed on March 9, 2024.",
            r"when.*incident.*happen": "The incident happened on March 4, 2024 at 1:43 AM.",
            
            # Person queries
            r"who.*charged": "John Smith was charged.",
            r"who.*defendant": "The defendant is John Smith.",
            r"who.*attorney": "The attorney is Sarah Johnson.",
            
            # Location queries
            r"where.*occur": "The incident occurred at 123 Main Street.",
            r"where.*happen": "It happened at 123 Main Street.",
            
            # Charge queries
            r"what.*charge": "The charge is theft.",
            r"what.*offense": "The offense is theft.",
            r"what.*crime": "The crime is theft.",
            
            # Default refusal for unsupported queries
            r"who.*judge": "I cannot answer that because no supporting evidence was found in the available documents.",
            r".*": "I cannot answer that question based on the available evidence."
        }
    
    async def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """
        Generate deterministic response based on query patterns.
        
        Args:
            prompt: Input prompt/query
            context: Optional context (ignored in stub)
            max_tokens: Maximum tokens (ignored in stub)
            temperature: Sampling temperature (ignored in stub)
        
        Returns:
            Deterministic response based on pattern matching
        """
        # Extract query from prompt (handle various prompt formats)
        query = self._extract_query(prompt)
        
        # Match against templates
        for pattern, response in self._templates.items():
            if re.search(pattern, query.lower()):
                return response
        
        # Default response if no pattern matches
        return "I cannot answer that question based on the available evidence."
    
    def generate_response_sync(
        self,
        prompt: str,
        context: Optional[str] = None
    ) -> str:
        """
        Synchronous version of generate_response for use in sync contexts.
        
        Args:
            prompt: Input prompt/query
            context: Optional context (ignored in stub)
        
        Returns:
            Deterministic response based on pattern matching
        """
        # Extract query from prompt (handle various prompt formats)
        query = self._extract_query(prompt)
        
        # Match against templates
        for pattern, response in self._templates.items():
            if re.search(pattern, query.lower()):
                return response
        
        # Default response if no pattern matches
        return "I cannot answer that question based on the available evidence."
    
    async def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract entities deterministically for testing.
        
        Args:
            text: Input text
        
        Returns:
            List of deterministic entities
        """
        entities = []
        
        # Simple pattern matching for common legal entities
        person_patterns = [
            r"\b([A-Z][a-z]+ [A-Z][a-z]+)\b",  # First Last names
            r"(?:defendant|plaintiff|attorney|officer)\s+([A-Z][a-z]+ [A-Z][a-z]+)"
        ]
        
        org_patterns = [
            r"([A-Z][a-z]+ (?:County|Police|Department|Court))",
            r"(State of [A-Z][a-z]+)"
        ]
        
        for pattern in person_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                entities.append({
                    "type": "PERSON",
                    "value": match.group(1),
                    "span_start": match.start(1),
                    "span_end": match.end(1),
                    "confidence": 0.9
                })
        
        for pattern in org_patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                entities.append({
                    "type": "ORG",
                    "value": match.group(1),
                    "span_start": match.start(1),
                    "span_end": match.end(1),
                    "confidence": 0.9
                })
        
        return entities
    
    def _extract_query(self, prompt: str) -> str:
        """
        Extract the actual query from various prompt formats.
        
        Args:
            prompt: Full prompt text
        
        Returns:
            Extracted query string
        """
        # Handle chat-style prompts
        if "Question:" in prompt:
            return prompt.split("Question:")[-1].strip()
        
        if "Query:" in prompt:
            return prompt.split("Query:")[-1].strip()
        
        # Handle context + question format
        lines = prompt.split('\n')
        for line in reversed(lines):
            line = line.strip()
            if line and not line.startswith('Context:') and not line.startswith('Document:'):
                return line
        
        # Default: return the prompt as-is
        return prompt.strip()