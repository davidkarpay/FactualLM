"""Base parser interface and result classes."""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class ParseResult:
    """Result from document parsing."""
    
    text: str
    pages: int
    page_texts: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    structured_data: Optional[List[Dict[str, Any]]] = None
    ocr_performed: bool = False


class BaseParser(ABC):
    """Abstract base class for document parsers."""
    
    @abstractmethod
    def parse(self, file_obj, **kwargs) -> ParseResult:
        """
        Parse document and extract text.
        
        Args:
            file_obj: File-like object to parse
            **kwargs: Additional parser-specific options
        
        Returns:
            ParseResult with extracted content
        """
        pass
    
    @abstractmethod
    def can_parse(self, mime_type: str) -> bool:
        """
        Check if parser can handle given MIME type.
        
        Args:
            mime_type: MIME type to check
        
        Returns:
            True if parser can handle this type
        """
        pass
    
    def extract_metadata(self, file_obj) -> Dict[str, Any]:
        """
        Extract metadata from document.
        
        Args:
            file_obj: File-like object
        
        Returns:
            Dictionary of metadata
        """
        return {}