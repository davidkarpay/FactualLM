"""LLM adapter interface for future use."""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class LLMAdapter(ABC):
    """Abstract base class for LLM adapters."""
    
    @abstractmethod
    async def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """
        Generate response from LLM.
        
        Args:
            prompt: Input prompt
            context: Optional context
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
        
        Returns:
            Generated response
        """
        pass
    
    @abstractmethod
    async def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """
        Extract entities from text.
        
        Args:
            text: Input text
        
        Returns:
            List of extracted entities
        """
        pass


class LocalStubAdapter(LLMAdapter):
    """Stub adapter for local-first operation."""
    
    async def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Return a stub response."""
        return "LLM functionality is disabled in local-first mode."
    
    async def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """Return empty entities list."""
        return []


class OllamaAdapter(LLMAdapter):
    """Adapter for Ollama local LLM."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama2"):
        self.base_url = base_url
        self.model = model
    
    async def generate_response(
        self,
        prompt: str,
        context: Optional[str] = None,
        max_tokens: int = 1000,
        temperature: float = 0.7
    ) -> str:
        """Generate response using Ollama."""
        # TODO: Implement Ollama integration
        raise NotImplementedError("Ollama integration not yet implemented")
    
    async def extract_entities(self, text: str) -> List[Dict[str, Any]]:
        """Extract entities using Ollama."""
        # TODO: Implement entity extraction
        raise NotImplementedError("Entity extraction not yet implemented")


def get_llm_adapter() -> LLMAdapter:
    """Get the configured LLM adapter."""
    from app.core.config import settings
    
    if not settings.ENABLE_LLM:
        return LocalStubAdapter()
    
    if settings.LLM_PROVIDER == "ollama":
        return OllamaAdapter()
    
    return LocalStubAdapter()