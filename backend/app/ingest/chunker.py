"""Document chunking with layout awareness."""
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class ChunkResult:
    """Result from chunking operation."""
    
    text: str
    span_start: int
    span_end: int
    page: Optional[int] = None
    bbox: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = None
    chunk_id: Optional[str] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class DocumentChunker:
    """Layout-aware document chunker."""
    
    def __init__(
        self,
        chunk_size: int = 1000,
        overlap: int = 200,
        preserve_sentences: bool = False,
        preserve_paragraphs: bool = False
    ):
        """
        Initialize chunker.
        
        Args:
            chunk_size: Maximum size of each chunk
            overlap: Number of characters to overlap between chunks
            preserve_sentences: Try to preserve sentence boundaries
            preserve_paragraphs: Try to preserve paragraph boundaries
        """
        self.chunk_size = chunk_size
        self.overlap = min(overlap, chunk_size - 1)
        self.preserve_sentences = preserve_sentences
        self.preserve_paragraphs = preserve_paragraphs
    
    def chunk_text(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[ChunkResult]:
        """
        Chunk text into overlapping segments.
        
        Args:
            text: Text to chunk
            metadata: Optional metadata to attach to chunks
        
        Returns:
            List of chunks
        """
        if not text:
            return []
        
        if len(text) <= self.chunk_size:
            return [ChunkResult(
                text=text,
                span_start=0,
                span_end=len(text),
                metadata=metadata or {}
            )]
        
        chunks = []
        
        if self.preserve_paragraphs:
            chunks = self._chunk_by_paragraphs(text, metadata)
        elif self.preserve_sentences:
            chunks = self._chunk_by_sentences(text, metadata)
        else:
            chunks = self._chunk_by_size(text, metadata)
        
        return chunks
    
    def _chunk_by_size(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[ChunkResult]:
        """Simple size-based chunking with overlap."""
        chunks = []
        start = 0
        
        while start < len(text):
            # Calculate end position
            end = min(start + self.chunk_size, len(text))
            
            # Extract chunk
            chunk_text = text[start:end]
            
            chunks.append(ChunkResult(
                text=chunk_text,
                span_start=start,
                span_end=end,
                metadata=metadata or {}
            ))
            
            # Move to next chunk with overlap
            if end >= len(text):
                break
            
            start = end - self.overlap
        
        return chunks
    
    def _chunk_by_sentences(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[ChunkResult]:
        """Chunk while trying to preserve sentence boundaries."""
        # Simple sentence splitting (can be improved with spaCy)
        sentence_pattern = r'[.!?]\s+'
        sentences = re.split(sentence_pattern, text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        current_start = 0
        
        for i, sentence in enumerate(sentences):
            sentence_length = len(sentence)
            
            if current_length + sentence_length > self.chunk_size and current_chunk:
                # Save current chunk
                chunk_text = ". ".join(current_chunk) + "."
                chunks.append(ChunkResult(
                    text=chunk_text,
                    span_start=current_start,
                    span_end=current_start + len(chunk_text),
                    metadata=metadata or {}
                ))
                
                # Start new chunk with overlap
                if self.overlap > 0 and current_chunk:
                    # Keep last sentence for overlap
                    current_chunk = [current_chunk[-1], sentence]
                    current_start = current_start + len(". ".join(current_chunk[:-1])) + 2
                else:
                    current_chunk = [sentence]
                    current_start = current_start + current_length
                
                current_length = sum(len(s) for s in current_chunk)
            else:
                current_chunk.append(sentence)
                current_length += sentence_length
        
        # Add remaining chunk
        if current_chunk:
            chunk_text = ". ".join(current_chunk)
            if not chunk_text.endswith("."):
                chunk_text += "."
            chunks.append(ChunkResult(
                text=chunk_text,
                span_start=current_start,
                span_end=min(current_start + len(chunk_text), len(text)),
                metadata=metadata or {}
            ))
        
        return chunks if chunks else self._chunk_by_size(text, metadata)
    
    def _chunk_by_paragraphs(self, text: str, metadata: Optional[Dict[str, Any]] = None) -> List[ChunkResult]:
        """Chunk while trying to preserve paragraph boundaries."""
        paragraphs = text.split("\n\n")
        
        chunks = []
        current_chunk = []
        current_length = 0
        current_start = 0
        
        for paragraph in paragraphs:
            para_length = len(paragraph)
            
            if current_length + para_length > self.chunk_size and current_chunk:
                # Save current chunk
                chunk_text = "\n\n".join(current_chunk)
                chunks.append(ChunkResult(
                    text=chunk_text,
                    span_start=current_start,
                    span_end=current_start + len(chunk_text),
                    metadata=metadata or {}
                ))
                
                # Start new chunk
                current_chunk = [paragraph]
                current_start = current_start + current_length + 2  # +2 for \n\n
                current_length = para_length
            else:
                current_chunk.append(paragraph)
                current_length += para_length + (2 if current_chunk else 0)
        
        # Add remaining chunk
        if current_chunk:
            chunk_text = "\n\n".join(current_chunk)
            chunks.append(ChunkResult(
                text=chunk_text,
                span_start=current_start,
                span_end=min(current_start + len(chunk_text), len(text)),
                metadata=metadata or {}
            ))
        
        return chunks if chunks else self._chunk_by_size(text, metadata)
    
    def chunk_pages(self, pages: List[Dict[str, Any]]) -> List[ChunkResult]:
        """
        Chunk documents with page information.
        
        Args:
            pages: List of page dictionaries with 'page_num', 'text', and optional 'bbox'
        
        Returns:
            List of chunks with page information
        """
        all_chunks = []
        
        for page in pages:
            page_num = page["page_num"]
            page_text = page.get("text", "")
            page_bbox = page.get("bbox")
            
            # Chunk this page's text
            page_chunks = self.chunk_text(page_text)
            
            # Add page information to each chunk
            for chunk in page_chunks:
                chunk.page = page_num
                if page_bbox:
                    chunk.bbox = page_bbox
            
            all_chunks.extend(page_chunks)
        
        return all_chunks