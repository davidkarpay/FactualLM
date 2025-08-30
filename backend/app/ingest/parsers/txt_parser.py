"""Plain text document parser."""
import chardet
from io import BytesIO

from .base import BaseParser, ParseResult


class TxtParser(BaseParser):
    """Parser for plain text documents."""
    
    def can_parse(self, mime_type: str) -> bool:
        """Check if this is a text file."""
        return mime_type in ["text/plain", "text/csv"]
    
    def parse(self, file_obj: BytesIO, **kwargs) -> ParseResult:
        """
        Parse text document.
        
        Args:
            file_obj: Text file object
        
        Returns:
            ParseResult with extracted text
        """
        file_obj.seek(0)
        raw_data = file_obj.read()
        
        # Detect encoding
        detection = chardet.detect(raw_data)
        encoding = detection.get("encoding", "utf-8")
        
        # Try to decode with detected encoding
        try:
            text = raw_data.decode(encoding)
        except (UnicodeDecodeError, TypeError):
            # Fallback to UTF-8 with error handling
            text = raw_data.decode("utf-8", errors="replace")
        
        return ParseResult(
            text=text,
            pages=1,
            page_texts=[{
                "page_num": 1,
                "text": text,
                "bbox": None
            }],
            metadata={
                "encoding": encoding,
                "size": len(raw_data)
            }
        )