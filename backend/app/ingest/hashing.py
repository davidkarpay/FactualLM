"""File hashing utilities for deduplication and integrity."""
import hashlib
from io import BytesIO


def calculate_file_hash(file_obj: BytesIO, chunk_size: int = 8192) -> str:
    """
    Calculate SHA256 hash of a file.
    
    Args:
        file_obj: File-like object to hash
        chunk_size: Size of chunks to read
    
    Returns:
        Hexadecimal SHA256 hash string
    """
    # Save current position
    original_position = file_obj.tell()
    
    # Calculate hash
    sha256_hash = hashlib.sha256()
    file_obj.seek(0)
    
    while True:
        chunk = file_obj.read(chunk_size)
        if not chunk:
            break
        sha256_hash.update(chunk)
    
    # Restore original position
    file_obj.seek(original_position)
    
    return sha256_hash.hexdigest()


def verify_hash(file_obj: BytesIO, expected_hash: str) -> bool:
    """
    Verify file hash matches expected value.
    
    Args:
        file_obj: File-like object to verify
        expected_hash: Expected SHA256 hash
    
    Returns:
        True if hash matches, False otherwise
    """
    calculated_hash = calculate_file_hash(file_obj)
    return calculated_hash == expected_hash