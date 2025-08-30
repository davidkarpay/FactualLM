# FactualLM

A fact-focused legal document discovery pipeline that ingests documents, extracts facts with precise provenance, builds timelines, and provides grounded chat capabilities.

## Features

- **Document Ingestion**: Support for PDF, DOCX, XLSX, TXT, and CSV files
- **OCR Support**: Automatic OCR for scanned PDFs using Tesseract
- **Layout-Aware Chunking**: Preserves document structure and context
- **Local-First**: All processing runs offline by default
- **Fact Extraction**: Extract entities, facts, and events with provenance tracking
- **Timeline Generation**: Build chronological timelines from extracted events
- **Grounded Chat**: RAG-backed chat that only responds with evidence

## Project Structure

```
factuallm/
├── backend/           # FastAPI backend
│   ├── app/
│   │   ├── api/       # API endpoints
│   │   ├── core/      # Configuration and security
│   │   ├── db/        # Database models and connections
│   │   ├── ingest/    # Document parsing and chunking
│   │   └── llm/       # LLM adapter interface
│   ├── tests/         # Comprehensive test suite
│   └── pyproject.toml # Python dependencies
├── frontend/          # React frontend
├── docs/             # Documentation
└── docker-compose.yml # Container setup
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Git
- Make

### Development Setup

```bash
# Clone repository
git clone https://github.com/davidkarpay/FactualLM.git
cd FactualLM

# Setup development environment
make dev

# Run tests
make test

# Start the API server
make run

# Start frontend (in another terminal)
make run-frontend
```

### Using Docker

```bash
# Start all services
docker-compose up -d

# View logs
make docker-logs

# Stop services
make docker-down
```

## API Endpoints

### Document Ingestion

- `POST /api/v1/ingest` - Upload and process documents
- `GET /api/v1/documents` - List all documents
- `GET /api/v1/documents/{id}` - Get document metadata
- `GET /api/v1/passages` - Search passages

### Example Usage

```bash
# Upload a document
curl -X POST "http://localhost:8000/api/v1/ingest" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf" \
  -F "source_type=STATE_DISCOVERY"

# List documents
curl "http://localhost:8000/api/v1/documents"

# Search passages
curl "http://localhost:8000/api/v1/passages?q=contract&limit=10"
```

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
DEBUG=true

# Database
DATABASE_URL=sqlite:///./factuallm.db

# Document Processing
MAX_UPLOAD_SIZE_MB=100
CHUNK_SIZE=1000
CHUNK_OVERLAP=200

# OCR (optional)
ENABLE_OCR=false
TESSERACT_PATH=/usr/bin/tesseract

# LLM (disabled by default)
ENABLE_LLM=false
LLM_PROVIDER=none
```

## Supported File Types

- **PDF**: Text extraction with OCR fallback for scanned documents
- **DOCX**: Microsoft Word documents with paragraph and table support
- **XLSX**: Excel spreadsheets with multi-sheet support
- **CSV**: Comma-separated values with structured data preservation
- **TXT**: Plain text files with encoding detection

## Source Types

Documents must be tagged with one of these source types:

- `STATE_DISCOVERY`: Documents from state discovery
- `INVESTIGATION`: Investigation materials
- `DEFENSE_INTERNAL`: Internal defense documents

## Development

### Running Tests

```bash
# All tests
make test

# Unit tests only
make test-unit

# Integration tests only
make test-integration

# Coverage report
make coverage
```

### Code Quality

```bash
# Lint code
make lint

# Format code
make format

# Security check
make security-check
```

### Database

```bash
# Initialize database
make db-init

# Create migration
make db-migrate msg="Add new table"

# Apply migrations
make db-upgrade

# Rollback migration
make db-downgrade
```

## Architecture

FactualLM follows a clean, modular architecture:

1. **Ingestion Layer**: Handles file upload, validation, and parsing
2. **Processing Layer**: Chunks documents and extracts structured data
3. **Storage Layer**: SQLite (dev) / PostgreSQL (prod) with migration support
4. **API Layer**: RESTful FastAPI endpoints with comprehensive validation
5. **Frontend Layer**: React SPA with document upload and search

## Security

- Input validation and sanitization
- File type restrictions
- Size limits on uploads
- Local-first processing (no data leaves your system by default)
- Secrets detection in pre-commit hooks
- SQL injection prevention through ORM

## Testing Strategy

- **Unit Tests**: Individual components and functions
- **Property Tests**: Hypothesis-based testing for edge cases
- **Integration Tests**: End-to-end document processing flows
- **Coverage Target**: 70% minimum, 80% for production

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Make changes following our coding standards
4. Add tests for new functionality
5. Run the full test suite: `make test`
6. Commit with conventional commits: `git commit -m "feat: add amazing feature"`
7. Push and create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Roadmap

### Phase 1: Foundation ✅
- [x] Repository scaffold with quality gates
- [x] Document ingestion and normalization
- [x] Basic API endpoints
- [x] Test coverage ≥70%

### Phase 2: Fact Extraction 🚧
- [ ] Entity recognition and canonicalization
- [ ] Fact extraction with provenance tracking
- [ ] Timeline generation
- [ ] Enhanced search capabilities

### Phase 3: Grounded Chat 🔮
- [ ] RAG-backed question answering
- [ ] Citation tracking and verification
- [ ] Reasoning graph visualization
- [ ] Admin review queue for fact validation

## Support

- Create an issue for bug reports or feature requests
- Check the documentation in the `docs/` directory
- Review the test suite for usage examples