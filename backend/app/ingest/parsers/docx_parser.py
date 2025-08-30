"""DOCX document parser."""
from io import BytesIO

from docx import Document
from docx.opc.exceptions import PackageNotFoundError

from .base import BaseParser, ParseResult


class DocxParser(BaseParser):
    """Parser for DOCX documents."""
    
    def can_parse(self, mime_type: str) -> bool:
        """Check if this is a DOCX file."""
        return mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    
    def parse(self, file_obj: BytesIO, **kwargs) -> ParseResult:
        """
        Parse DOCX document.
        
        Args:
            file_obj: DOCX file object
        
        Returns:
            ParseResult with extracted text
        
        Raises:
            ValueError: If DOCX is invalid
        """
        file_obj.seek(0)
        
        try:
            doc = Document(file_obj)
            
            # Extract text from paragraphs
            paragraphs = []
            for para in doc.paragraphs:
                if para.text.strip():
                    paragraphs.append(para.text)
            
            # Extract text from tables
            tables_text = []
            for table in doc.tables:
                for row in table.rows:
                    row_text = []
                    for cell in row.cells:
                        if cell.text.strip():
                            row_text.append(cell.text)
                    if row_text:
                        tables_text.append(" | ".join(row_text))
            
            # Combine all text
            all_text = "\n".join(paragraphs)
            if tables_text:
                all_text += "\n\n" + "\n".join(tables_text)
            
            # Extract metadata
            metadata = self._extract_docx_metadata(doc)
            
            return ParseResult(
                text=all_text,
                pages=1,  # DOCX doesn't have fixed pages
                page_texts=[{
                    "page_num": 1,
                    "text": all_text,
                    "bbox": None
                }],
                metadata=metadata
            )
            
        except PackageNotFoundError:
            raise ValueError("Invalid DOCX file")
        except Exception as e:
            raise ValueError(f"Error parsing DOCX: {str(e)}")
    
    def _extract_docx_metadata(self, doc: Document) -> dict:
        """Extract metadata from DOCX."""
        metadata = {}
        
        core_props = doc.core_properties
        if core_props:
            metadata.update({
                "title": core_props.title or "",
                "author": core_props.author or "",
                "subject": core_props.subject or "",
                "keywords": core_props.keywords or "",
                "created": str(core_props.created) if core_props.created else "",
                "modified": str(core_props.modified) if core_props.modified else "",
                "last_modified_by": core_props.last_modified_by or "",
            })
        
        metadata["paragraph_count"] = len(doc.paragraphs)
        metadata["table_count"] = len(doc.tables)
        
        return metadata