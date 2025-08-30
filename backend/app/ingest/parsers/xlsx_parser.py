"""Excel document parser."""
from io import BytesIO

import pandas as pd

from .base import BaseParser, ParseResult


class XlsxParser(BaseParser):
    """Parser for Excel documents."""
    
    def can_parse(self, mime_type: str) -> bool:
        """Check if this is an Excel file."""
        return mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    
    def parse(self, file_obj: BytesIO, **kwargs) -> ParseResult:
        """
        Parse Excel document.
        
        Args:
            file_obj: Excel file object
        
        Returns:
            ParseResult with extracted text and structured data
        """
        file_obj.seek(0)
        
        try:
            # Read all sheets
            excel_file = pd.ExcelFile(file_obj)
            
            all_text = []
            structured_data = []
            
            for sheet_name in excel_file.sheet_names:
                df = pd.read_excel(excel_file, sheet_name=sheet_name)
                
                # Add sheet header
                all_text.append(f"=== Sheet: {sheet_name} ===")
                
                # Convert to text
                if not df.empty:
                    # Add column headers
                    all_text.append(" | ".join(str(col) for col in df.columns))
                    all_text.append("-" * 40)
                    
                    # Add rows
                    for _, row in df.iterrows():
                        all_text.append(" | ".join(str(val) for val in row.values))
                    
                    # Store structured data
                    sheet_data = df.to_dict("records")
                    for record in sheet_data:
                        record["_sheet"] = sheet_name
                    structured_data.extend(sheet_data)
                
                all_text.append("")  # Empty line between sheets
            
            full_text = "\n".join(all_text)
            
            return ParseResult(
                text=full_text,
                pages=len(excel_file.sheet_names),
                page_texts=[{
                    "page_num": i + 1,
                    "text": sheet_text,
                    "bbox": None
                } for i, sheet_text in enumerate(all_text)],
                metadata={
                    "sheet_count": len(excel_file.sheet_names),
                    "sheet_names": excel_file.sheet_names
                },
                structured_data=structured_data
            )
            
        except Exception as e:
            raise ValueError(f"Error parsing Excel file: {str(e)}")