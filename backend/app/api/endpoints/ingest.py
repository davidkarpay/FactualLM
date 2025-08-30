"""Document ingestion endpoints."""
import hashlib
from datetime import datetime
from io import BytesIO
from typing import Dict, List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.database import get_db
from app.db.models import Document, Passage
from app.ingest.chunker import DocumentChunker
from app.ingest.hashing import calculate_file_hash
from app.ingest.parsers import CsvParser, DocxParser, PDFParser, TxtParser, XlsxParser
from app.ingest.validators import get_mime_type, validate_mime_type

router = APIRouter()

# Initialize parsers
parsers = [
    PDFParser(),
    DocxParser(),
    TxtParser(),
    CsvParser(),
    XlsxParser(),
]

# Initialize chunker
chunker = DocumentChunker(
    chunk_size=settings.CHUNK_SIZE,
    overlap=settings.CHUNK_OVERLAP,
    preserve_sentences=True
)


@router.post("/ingest")
async def ingest_document(
    file: UploadFile = File(...),
    source_type: str = Form(...),
    db: Session = Depends(get_db)
) -> Dict:
    """
    Ingest a document and extract passages.
    
    Args:
        file: Uploaded file
        source_type: Type of source (STATE_DISCOVERY, INVESTIGATION, DEFENSE_INTERNAL)
        db: Database session
    
    Returns:
        Dictionary with document_id
    
    Raises:
        HTTPException: For various validation errors
    """
    # Validate source type
    if source_type not in settings.VALID_SOURCE_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid source_type. Must be one of: {settings.VALID_SOURCE_TYPES}"
        )
    
    # Read file content
    content = await file.read()
    file_obj = BytesIO(content)
    
    # Check file size
    if len(content) > settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="File too large"
        )
    
    # Validate MIME type
    mime_type = get_mime_type(file_obj, file.filename)
    if not validate_mime_type(mime_type):
        raise HTTPException(
            status_code=415,
            detail="Unsupported file type"
        )
    
    # Calculate hash for deduplication
    file_hash = calculate_file_hash(file_obj)
    
    # Check for existing document
    existing_doc = db.query(Document).filter(Document.hash_sha256 == file_hash).first()
    if existing_doc:
        return {"document_id": existing_doc.id}
    
    # Find appropriate parser
    parser = None
    for p in parsers:
        if p.can_parse(mime_type):
            parser = p
            break
    
    if not parser:
        raise HTTPException(
            status_code=415,
            detail="No parser available for this file type"
        )
    
    try:
        # Parse document
        parse_result = parser.parse(file_obj)
        
        # Create document record
        document = Document(
            filename=file.filename,
            mime=mime_type,
            hash_sha256=file_hash,
            pages=parse_result.pages,
            source_type=source_type,
            uploaded_at=datetime.utcnow(),
            meta=parse_result.metadata
        )
        
        db.add(document)
        db.flush()  # Get the document ID
        
        # Chunk the document
        if parse_result.page_texts:
            chunks = chunker.chunk_pages(parse_result.page_texts)
        else:
            chunks = chunker.chunk_text(parse_result.text)
        
        # Create passage records
        for i, chunk in enumerate(chunks):
            passage = Passage(
                document_id=document.id,
                page=chunk.page or 1,
                span_start=chunk.span_start,
                span_end=chunk.span_end,
                text=chunk.text,
                bbox_json=chunk.bbox,
                chunk_id=f"{document.id}_{i}"
            )
            db.add(passage)
        
        db.commit()
        
        return {"document_id": document.id}
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")