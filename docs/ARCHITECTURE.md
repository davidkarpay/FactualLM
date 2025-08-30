# FactualLM Architecture

## Overview

FactualLM is designed as a fact-focused legal document discovery pipeline with a local-first approach. The system prioritizes accuracy, provenance tracking, and verifiable fact extraction over broad functionality.

## Design Principles

### 1. Local-First Processing
- All document processing happens locally by default
- No data leaves the system without explicit configuration
- Self-contained deployment with minimal external dependencies

### 2. Fact-Focused Approach
- Extract discrete, verifiable facts rather than general summaries
- Maintain precise provenance for every extracted fact
- Track source types to understand document context

### 3. Test-Driven Development
- Comprehensive test coverage (≥70% minimum)
- Property-based testing for edge cases
- Integration tests for complete workflows

### 4. Clean Architecture
- Modular design with clear separation of concerns
- Abstract interfaces for extensibility
- Dependency injection for testability

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   API Gateway   │    │   Processing    │
│                 │    │                 │    │   Pipeline      │
│ React SPA       │◄──►│ FastAPI         │◄──►│ Ingestion       │
│ Document Upload │    │ REST Endpoints  │    │ Parsing         │
│ Search UI       │    │ Validation      │    │ Chunking        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   Database      │    │   File Storage  │
                       │                 │    │                 │
                       │ SQLite/PgSQL    │    │ Local FS        │
                       │ Documents       │    │ Temp Files      │
                       │ Passages        │    │ OCR Cache       │
                       │ Facts/Events    │    │ Uploads         │
                       └─────────────────┘    └─────────────────┘
```

## Core Components

### 1. Ingestion Pipeline

**Purpose**: Transform various document formats into normalized, searchable passages.

**Flow**:
```
File Upload → Validation → Parser → Chunker → Storage
```

**Components**:
- **Validators**: MIME type checking, file size limits, security scanning
- **Parsers**: Format-specific extractors (PDF, DOCX, XLSX, CSV, TXT)
- **Chunker**: Layout-aware text segmentation with overlap
- **Storage**: Database persistence with metadata

### 2. Data Models

**Document**: Core document metadata
```python
class Document:
    id: int
    filename: str
    mime: str
    hash_sha256: str  # For deduplication
    pages: int
    source_type: str  # STATE_DISCOVERY | INVESTIGATION | DEFENSE_INTERNAL
    uploaded_at: datetime
    meta: dict  # Parser-specific metadata
```

**Passage**: Chunked text with provenance
```python
class Passage:
    id: int
    document_id: int
    page: int
    span_start: int  # Character offset in original text
    span_end: int
    text: str
    bbox_json: dict  # Bounding box for PDF positioning
    chunk_id: str
    embedding: List[float]  # For semantic search
```

### 3. Parser Architecture

**Base Interface**:
```python
class BaseParser(ABC):
    def parse(self, file_obj) -> ParseResult
    def can_parse(self, mime_type: str) -> bool
    def extract_metadata(self, file_obj) -> dict
```

**Specialized Parsers**:
- **PDFParser**: Uses PyPDF for text, falls back to OCR for scanned documents
- **DocxParser**: Extracts paragraphs and tables from Word documents
- **XlsxParser**: Processes Excel sheets with structured data preservation
- **CsvParser**: Handles CSV with both text and structured representations
- **TxtParser**: Plain text with encoding detection

### 4. Chunking Strategy

**Goals**:
- Maintain semantic coherence
- Preserve document structure
- Enable precise citation

**Methods**:
- **Size-based**: Fixed character limits with overlap
- **Sentence-aware**: Preserve sentence boundaries when possible
- **Paragraph-aware**: Maintain paragraph structure
- **Page-aware**: Never split across pages for PDFs

### 5. API Design

**RESTful Principles**:
- Resource-oriented URLs
- HTTP status codes for error handling
- JSON for data exchange
- Pagination for large result sets

**Endpoints**:
```
POST /api/v1/ingest           # Upload and process documents
GET  /api/v1/documents        # List documents
GET  /api/v1/documents/{id}   # Get document metadata
GET  /api/v1/passages         # Search passages
```

## Future Architecture (Phase 2+)

### Fact Extraction Pipeline

```
Passages → NER → Entity Resolution → Fact Extraction → Event Generation
```

**Components**:
- **Named Entity Recognition**: spaCy-based entity extraction
- **Entity Resolution**: Canonicalization and alias mapping
- **Fact Templates**: Rule-based fact pattern matching
- **Event Synthesis**: Timeline generation from facts

### Grounded Chat System

```
Question → Passage Retrieval → LLM Processing → Answer + Citations
```

**Components**:
- **Vector Search**: Semantic similarity for passage retrieval
- **LLM Adapter**: Pluggable interface for different LLM providers
- **Citation Engine**: Precise source tracking for every claim
- **Refusal System**: Reject questions without evidence

## Security Architecture

### Input Validation
- File type restrictions based on MIME detection
- Size limits to prevent resource exhaustion
- Malware scanning for uploaded files
- SQL injection prevention through ORM

### Data Protection
- Local-first processing (no external API calls by default)
- Secure file handling with temporary cleanup
- Hash-based deduplication
- Audit logging for sensitive operations

### Access Control (Future)
- Role-based access control
- Document-level permissions
- Admin review queue for fact validation
- Audit trails for all modifications

## Performance Considerations

### Scalability
- Async processing for large documents
- Streaming for memory-efficient parsing
- Database indexing for fast queries
- Caching for frequently accessed content

### Resource Management
- Configurable chunk sizes for memory control
- Temporary file cleanup
- Connection pooling for database access
- Background processing for heavy operations

## Testing Strategy

### Unit Tests
- Individual parser testing with fixtures
- Chunker boundary validation
- API endpoint behavior verification
- Database model validation

### Property-Based Tests
- Passage span boundary checking
- Text extraction consistency
- Unicode handling verification
- Chunking invariants

### Integration Tests
- End-to-end document processing
- Concurrent upload handling
- Error recovery scenarios
- Performance benchmarking

## Deployment Architecture

### Development
```
Local SQLite + File System + Single Process
```

### Production
```
PostgreSQL + Object Storage + Load Balancer + Multiple Workers
```

### Docker Deployment
```yaml
services:
  backend:  # FastAPI application
  frontend: # React SPA
  db:       # PostgreSQL
  ocr:      # Tesseract service (optional)
```

## Extension Points

### Custom Parsers
Implement `BaseParser` interface for new document formats:
```python
class CustomParser(BaseParser):
    def can_parse(self, mime_type: str) -> bool: ...
    def parse(self, file_obj) -> ParseResult: ...
```

### LLM Providers
Implement `LLMAdapter` interface for new LLM services:
```python
class CustomLLM(LLMAdapter):
    async def generate_response(self, prompt: str) -> str: ...
    async def extract_entities(self, text: str) -> List[dict]: ...
```

### Storage Backends
Replace database layer for different storage solutions:
```python
# Current: SQLAlchemy ORM
# Future: Abstract repository pattern
```

## Quality Gates

### Pre-commit Hooks
- Code formatting (Black, isort)
- Linting (Ruff)
- Type checking (mypy)
- Security scanning (bandit, detect-secrets)

### CI/CD Pipeline
- Automated testing on every commit
- Coverage reporting and enforcement
- Security vulnerability scanning
- Performance regression testing

This architecture supports the three-phase development plan while maintaining flexibility for future enhancements and requirements.