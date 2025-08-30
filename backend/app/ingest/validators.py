"""Document validation utilities."""
import mimetypes
from io import BytesIO
from typing import Optional

from app.core.config import settings


def get_mime_type(file_obj: Optional[BytesIO], filename: str) -> str:
    """
    Determine MIME type from file content or extension.
    
    Args:
        file_obj: File-like object containing file data
        filename: Name of the file
    
    Returns:
        MIME type string
    
    Raises:
        ValueError: If file is empty or cannot determine type
    """
    if file_obj is not None:
        # Check if file is empty
        file_obj.seek(0, 2)  # Seek to end
        size = file_obj.tell()
        file_obj.seek(0)  # Reset to beginning
        
        if size == 0:
            raise ValueError("Empty file")
        
        # Check file signatures
        file_obj.seek(0)
        header = file_obj.read(16)
        file_obj.seek(0)
        
        # PDF signature
        if header.startswith(b"%PDF"):
            return "application/pdf"
        
        # DOCX/XLSX (ZIP-based formats)
        if header.startswith(b"PK\x03\x04"):
            if filename.endswith(".docx"):
                return "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            elif filename.endswith(".xlsx"):
                return "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        
        # Try to detect text files
        try:
            file_obj.seek(0)
            sample = file_obj.read(1024)
            file_obj.seek(0)
            sample.decode("utf-8")
            
            if filename.endswith(".csv"):
                return "text/csv"
            return "text/plain"
        except UnicodeDecodeError:
            pass
    
    # Fallback to extension-based detection
    mime_type, _ = mimetypes.guess_type(filename)
    
    if mime_type:
        return mime_type
    
    # Default for unknown binary files
    return "application/octet-stream"


def validate_mime_type(mime_type: str) -> bool:
    """
    Check if MIME type is allowed.
    
    Args:
        mime_type: MIME type to validate
    
    Returns:
        True if allowed, False otherwise
    """
    # Special case: text/plain is allowed for CSV files
    if mime_type == "text/plain":
        return True
    
    return mime_type in settings.ALLOWED_MIME_TYPES