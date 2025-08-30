"""Test document parsers for different file formats."""
import pytest
from io import BytesIO

from app.ingest.parsers import PDFParser, DocxParser, TxtParser, CsvParser, XlsxParser
from app.ingest.parsers.base import BaseParser, ParseResult




class XlsxParser(BaseParser):
    """Mock Excel parser."""
    def parse(self, file_obj):
        raise NotImplementedError("XlsxParser not yet implemented")