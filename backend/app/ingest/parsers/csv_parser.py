"""CSV document parser."""
import csv
from io import BytesIO, StringIO

from .base import BaseParser, ParseResult


class CsvParser(BaseParser):
    """Parser for CSV documents."""
    
    def can_parse(self, mime_type: str) -> bool:
        """Check if this is a CSV file."""
        return mime_type in ["text/csv", "text/plain"]
    
    def parse(self, file_obj: BytesIO, **kwargs) -> ParseResult:
        """
        Parse CSV document.
        
        Args:
            file_obj: CSV file object
        
        Returns:
            ParseResult with extracted text and structured data
        """
        file_obj.seek(0)
        
        # Read and decode the CSV
        content = file_obj.read()
        
        try:
            text = content.decode("utf-8")
        except UnicodeDecodeError:
            text = content.decode("utf-8", errors="replace")
        
        # Parse CSV
        csv_reader = csv.DictReader(StringIO(text))
        
        structured_data = []
        text_lines = []
        
        # Get headers
        headers = csv_reader.fieldnames or []
        if headers:
            text_lines.append(" | ".join(headers))
            text_lines.append("-" * 40)
        
        # Parse rows
        for row in csv_reader:
            structured_data.append(dict(row))
            text_lines.append(" | ".join(str(v) for v in row.values()))
        
        # Create text representation
        full_text = "\n".join(text_lines)
        
        return ParseResult(
            text=full_text,
            pages=1,
            page_texts=[{
                "page_num": 1,
                "text": full_text,
                "bbox": None
            }],
            metadata={
                "columns": headers,
                "row_count": len(structured_data)
            },
            structured_data=structured_data
        )