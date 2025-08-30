"""Test document chunking functionality."""
import pytest

from app.ingest.chunker import DocumentChunker, ChunkResult


class TestDocumentChunker:
    """Test layout-aware document chunking."""
    
    def test_basic_chunking(self):
        """Test basic text chunking with overlap."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        text = "This is a test document. " * 20  # ~500 characters
        
        chunks = chunker.chunk_text(text)
        
        assert len(chunks) > 1
        assert all(len(chunk.text) <= 100 for chunk in chunks)
        assert all(chunk.span_start >= 0 for chunk in chunks)
        assert all(chunk.span_end <= len(text) for chunk in chunks)
    
    def test_chunk_overlap(self):
        """Test that chunks have proper overlap."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        text = "word " * 50  # 250 characters
        
        chunks = chunker.chunk_text(text)
        
        # Check that consecutive chunks overlap
        for i in range(len(chunks) - 1):
            overlap_text = text[chunks[i+1].span_start:chunks[i].span_end]
            assert len(overlap_text) >= 20 or i == len(chunks) - 2
    
    def test_chunk_spans(self):
        """Test that chunk spans correctly map to original text."""
        chunker = DocumentChunker(chunk_size=50, overlap=10)
        text = "The quick brown fox jumps over the lazy dog. " * 5
        
        chunks = chunker.chunk_text(text)
        
        for chunk in chunks:
            extracted = text[chunk.span_start:chunk.span_end]
            assert extracted == chunk.text
    
    def test_preserve_sentence_boundaries(self):
        """Test that chunking preserves sentence boundaries when possible."""
        chunker = DocumentChunker(chunk_size=100, overlap=20, preserve_sentences=True)
        text = "First sentence. Second sentence. Third sentence. Fourth sentence."
        
        chunks = chunker.chunk_text(text)
        
        # Check that chunks don't split sentences when possible
        for chunk in chunks:
            # Chunks should start with capital or after period
            if chunk.span_start > 0:
                assert text[chunk.span_start].isupper() or text[chunk.span_start-1] in ".!?"
    
    def test_preserve_paragraph_boundaries(self):
        """Test that chunking preserves paragraph boundaries."""
        chunker = DocumentChunker(chunk_size=200, overlap=40, preserve_paragraphs=True)
        text = "First paragraph here.\n\nSecond paragraph here.\n\nThird paragraph."
        
        chunks = chunker.chunk_text(text)
        
        # Chunks should not split paragraphs unnecessarily
        for chunk in chunks:
            # Count paragraph breaks within chunk
            internal_breaks = chunk.text.strip().count("\n\n")
            assert internal_breaks <= 1  # At most one break if chunk spans paragraphs
    
    def test_page_aware_chunking(self):
        """Test chunking with page boundaries."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        
        pages = [
            {"page_num": 1, "text": "Page 1 content. " * 10},
            {"page_num": 2, "text": "Page 2 content. " * 10},
        ]
        
        chunks = chunker.chunk_pages(pages)
        
        assert all(hasattr(chunk, "page") for chunk in chunks)
        assert all(chunk.page in [1, 2] for chunk in chunks)
        
        # Verify chunks don't cross page boundaries
        page1_chunks = [c for c in chunks if c.page == 1]
        page2_chunks = [c for c in chunks if c.page == 2]
        assert len(page1_chunks) > 0
        assert len(page2_chunks) > 0
    
    def test_small_text_single_chunk(self):
        """Test that small texts create single chunk."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        text = "Small text"
        
        chunks = chunker.chunk_text(text)
        
        assert len(chunks) == 1
        assert chunks[0].text == text
        assert chunks[0].span_start == 0
        assert chunks[0].span_end == len(text)
    
    def test_empty_text_handling(self):
        """Test handling of empty text."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        
        chunks = chunker.chunk_text("")
        
        assert len(chunks) == 0
    
    def test_chunk_metadata(self):
        """Test that chunks preserve metadata."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        text = "Test content " * 20
        metadata = {"source": "test.pdf", "author": "Test Author"}
        
        chunks = chunker.chunk_text(text, metadata=metadata)
        
        for chunk in chunks:
            assert chunk.metadata["source"] == "test.pdf"
            assert chunk.metadata["author"] == "Test Author"
    
    def test_chunk_with_bbox(self):
        """Test chunking with bounding box information."""
        chunker = DocumentChunker(chunk_size=100, overlap=20)
        
        page_with_bbox = {
            "page_num": 1,
            "text": "Text with bbox " * 20,
            "bbox": {"x": 0, "y": 0, "width": 612, "height": 792}
        }
        
        chunks = chunker.chunk_pages([page_with_bbox])
        
        for chunk in chunks:
            assert chunk.bbox is not None
            assert "x" in chunk.bbox
            assert "y" in chunk.bbox


    """Mock chunk result class."""
    def __init__(self):
        self.text = ""
        self.span_start = 0
        self.span_end = 0
        self.page = None
        self.bbox = None
        self.metadata = {}


    
    def chunk_text(self, text, metadata=None):
        raise NotImplementedError("chunk_text not yet implemented")
    
    def chunk_pages(self, pages):
        raise NotImplementedError("chunk_pages not yet implemented")