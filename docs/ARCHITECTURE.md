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

**Phase 1 Endpoints**:
```
POST /api/v1/ingest           # Upload and process documents
GET  /api/v1/documents        # List documents
GET  /api/v1/documents/{id}   # Get document metadata
GET  /api/v1/passages         # Search passages
```

**Phase 2 Endpoints**:
```
POST /api/v1/extract/facts    # Extract facts and events from document
GET  /api/v1/extract/entities # Get extracted entities
GET  /api/v1/timeline/        # Query timeline with filtering
GET  /api/v1/timeline/summary # Get timeline statistics
GET  /api/v1/timeline/events/{id} # Get event details
```

**Phase 3 Endpoints**:
```
POST /api/v1/chat             # Grounded question answering with citations
POST /api/v1/admin/facts/{id}/resolve # Admin fact resolution
GET  /api/v1/admin/facts/{id}/audit   # Fact audit trail
GET  /api/v1/admin/audit      # Recent audit entries
```

## Phase 2 Architecture (Completed)

### Fact Extraction Pipeline

```
Document Text → Entity Extraction → Fact Templates → Event Detection → Storage
                      ↓                ↓              ↓
                   spaCy NER     Rule Patterns   Temporal Parse
                      ↓                ↓              ↓
                 Normalization  Provenance Track  Timeline Gen
```

**Components**:
- **EntityExtractor**: spaCy-based NER with type mapping and normalization
- **FactExtractor**: Rule-based templates for legal fact patterns  
- **EventExtractor**: Temporal pattern recognition for timeline events
- **ExtractionPipeline**: Orchestrator coordinating all extraction steps

## Phase 3 Architecture (Current)

### Grounded Chat System

```
Question → Retrieval → Evidence Evaluation → Answer Composition → Response
    ↓         ↓              ↓                    ↓                ↓
  Query    Passages      Threshold Check      Citations      JSON Response
 Analysis   Facts         k >= 4 sources      + Graph        + Reasoning
           Events         Refuse if < k      Generation       Graph
```

**Chat Flow Diagram**:
```
┌─────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   User      │    │   Retrieval     │    │   Composer      │
│   Query     │───►│   System        │───►│   + LLM         │
└─────────────┘    │                 │    │                 │
                   │ • Passages      │    │ • Evidence      │
                   │ • Facts         │    │   Evaluation    │
                   │ • Events        │    │ • Citation Gen  │
                   │ • Scoring       │    │ • Graph Build   │
                   └─────────────────┘    └─────────────────┘
                            │                       │
                            ▼                       ▼
                   ┌─────────────────┐    ┌─────────────────┐
                   │   Database      │    │   Response      │
                   │                 │    │                 │ 
                   │ • Documents     │    │ • Answer        │
                   │ • Passages      │    │ • Citations[]   │
                   │ • Facts         │    │ • ReasonGraph   │
                   │ • Events        │    │ • Refusal       │
                   └─────────────────┘    └─────────────────┘
```

**Components**:
- **ChatRetriever**: Multi-modal retrieval across passages, facts, and events
- **ChatComposer**: Evidence evaluation and answer composition with citations
- **StubAdapter**: Deterministic LLM adapter for testing (default)
- **OllamaAdapter**: Optional local LLM integration (env-gated)
- **ReasoningGraph**: DAG showing evidence relationships (passage→fact→event)
- **Citation Engine**: Precise source tracking with 300-char quote limits

### Admin Resolution System

```
Fact Review → Admin Action → Audit Log → Updated Fact
     ↓            ↓             ↓            ↓
  Human      accept/reject/  Timestamp    Confidence
 Review      edit/merge      + Context     Update
```

**Admin Actions**:
- **accept**: Mark as verified (confidence = 1.0)
- **reject**: Mark as invalid (confidence = 0.0) 
- **edit**: Modify properties (predicate, attributes, confidence)
- **merge**: Combine with another fact, mark as duplicate
- **audit**: Full trail with user/IP/timestamp for compliance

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