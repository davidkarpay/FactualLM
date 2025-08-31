# FactualLM Testing Documentation

## Overview

FactualLM follows a comprehensive testing strategy based on Test-Driven Development (TDD) principles. Our testing approach ensures reliability, maintainability, and confidence in the system's behavior across all components.

## Testing Philosophy

### Test-Driven Development (TDD)
1. **Red**: Write failing tests first
2. **Green**: Implement minimal code to pass tests
3. **Refactor**: Improve code while keeping tests green

### Testing Pyramid
```
    /\
   /  \     Unit Tests (Fast, Isolated, Numerous)
  /____\    
 /      \   Integration Tests (Medium speed, Component interaction)
/________\  End-to-End Tests (Slow, Full system, Few but critical)
```

## Test Categories

### Unit Tests
**Purpose**: Test individual functions and methods in isolation.

**Coverage**: 75% minimum (Phase 2), aiming for 80%+ in production.

**Location**: `backend/tests/unit/`

**Phase 1 Examples**:
```python
# test_mime_validation.py
def test_valid_pdf_mime_type(self, sample_pdf_bytes):
    file_obj = BytesIO(sample_pdf_bytes)
    mime_type = get_mime_type(file_obj, "test.pdf")
    assert mime_type == "application/pdf"
    assert validate_mime_type(mime_type) is True

# test_hashing.py  
def test_sha256_hash_calculation(self, sample_pdf_bytes):
    file_obj = BytesIO(sample_pdf_bytes)
    calculated_hash = calculate_file_hash(file_obj)
    expected_hash = hashlib.sha256(sample_pdf_bytes).hexdigest()
    assert calculated_hash == expected_hash
```

**Phase 2 Examples**:
```python
# test_extraction/test_entities.py
def test_extract_persons(self):
    extractor = EntityExtractor()
    text = "John Smith was charged by District Attorney Sarah Johnson."
    
    entities = extractor.extract(text)
    
    person_entities = [e for e in entities if e["type"] == "PERSON"]
    assert len(person_entities) >= 2
    names = [e["value"] for e in person_entities]
    assert "John Smith" in names
    assert "Sarah Johnson" in names

# test_extraction/test_facts.py
def test_extract_charging_facts(self):
    extractor = FactExtractor()
    text = "The defendant John Smith is hereby charged with theft."
    entities = [{"type": "PERSON", "value": "John Smith", "span_start": 14, "span_end": 24}]
    
    facts = extractor.extract(text, entities)
    
    charging_facts = [f for f in facts if f["predicate"] == "charged_with"]
    assert len(charging_facts) >= 1
    assert facts[0]["subject_entity"] == "John Smith"
```

### Property-Based Tests
**Purpose**: Test invariants and edge cases using generated data.

**Tool**: Hypothesis library

**Location**: `backend/tests/property/`

**Examples**:
```python
from hypothesis import given, strategies as st

@given(
    text=st.text(min_size=1, max_size=10000),
    chunk_size=st.integers(min_value=10, max_value=1000),
    overlap=st.integers(min_value=0, max_value=100)
)
def test_span_bounds_never_exceed_text_length(self, text, chunk_size, overlap):
    """Property: span_end never exceeds text length."""
    assume(overlap < chunk_size)
    chunker = DocumentChunker(chunk_size=chunk_size, overlap=overlap)
    chunks = chunker.chunk_text(text)
    
    for chunk in chunks:
        assert chunk.span_start >= 0
        assert chunk.span_end <= len(text)
        assert chunk.span_start < chunk.span_end
```

### Integration Tests
**Purpose**: Test component interactions and workflows.

**Location**: `backend/tests/integration/`

**Examples**:
```python
def test_ingest_pdf_document(self, client, sample_pdf_bytes):
    """Test complete PDF ingestion workflow."""
    # Upload document
    response = client.post(
        "/ingest",
        files={"file": ("test.pdf", BytesIO(sample_pdf_bytes), "application/pdf")},
        data={"source_type": "STATE_DISCOVERY"}
    )
    assert response.status_code == 200
    
    # Verify passages created
    doc_id = response.json()["document_id"]
    passages_response = client.get(f"/passages?document_id={doc_id}")
    passages = passages_response.json()
    assert len(passages) > 0
```

### End-to-End Tests (Future)
**Purpose**: Test complete user workflows.

**Tool**: Playwright

**Examples**:
```python
def test_document_upload_and_search_workflow(page):
    """Test complete user workflow from upload to search."""
    # Navigate to application
    page.goto("http://localhost:5173")
    
    # Upload document
    page.set_input_files("#file-input", "test_fixtures/sample.pdf")
    page.click("text=Upload")
    
    # Wait for processing
    page.wait_for_selector("text=Document uploaded successfully")
    
    # Search for content
    page.fill("#search-input", "contract")
    page.click("#search-button")
    
    # Verify results
    results = page.locator(".search-result")
    expect(results).to_have_count_greater_than(0)
```

## Test Fixtures and Data

### Fixture Organization
```
tests/
├── fixtures/           # Test data files
│   ├── documents/      # Sample documents
│   ├── golden/         # Expected output files
│   └── corrupt/        # Invalid/malicious files
├── conftest.py         # Shared fixtures
└── unit/
    ├── test_*.py       # Unit test files
    └── fixtures/       # Unit-specific fixtures
```

### Sample Documents
**Purpose**: Consistent test data across all tests.

**Types**:
- **Simple PDF**: Basic text extraction
- **Complex PDF**: Multi-page, images, tables
- **Scanned PDF**: Requires OCR
- **DOCX**: Paragraphs and tables
- **XLSX**: Multiple sheets with data
- **CSV**: Structured data
- **TXT**: Plain text with various encodings

**Example Fixture**:
```python
@pytest.fixture
def sample_pdf_bytes():
    """Create a minimal but valid PDF for testing."""
    return b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/Resources<</Font<</F1<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>/MediaBox[0 0 612 792]/Contents 4 0 R>>endobj
4 0 obj<</Length 44>>stream
BT/F1 12 Tf 100 700 Td(Test Document)Tj ET
endstream
endobj
xref
0 5
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
0000000274 00000 n
trailer<</Size 5/Root 1 0 R>>
startxref
365
%%EOF"""
```

### Golden Files
**Purpose**: Expected outputs for deterministic testing.

**Structure**:
```json
{
    "document_id": 1,
    "expected_passages": [
        {
            "page": 1,
            "span_start": 0,
            "span_end": 13,
            "text": "Test Document"
        }
    ],
    "expected_facts": [
        {
            "predicate": "document_contains_text",
            "confidence": 1.0,
            "provenance": [...]
        }
    ]
}
```

## Running Tests

### Local Development
```bash
# All tests with coverage
make test

# Specific test categories
make test-unit
make test-integration  
make test-property

# Coverage report
make coverage

# Watch mode for TDD
pytest --looponfail tests/unit/test_parsers.py::TestPDFParser::test_parse_simple_pdf
```

### Continuous Integration
```yaml
# .github/workflows/test.yml
name: Tests
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          cd backend
          pip install poetry
          poetry install
      
      - name: Run tests
        run: |
          cd backend
          poetry run pytest --cov=app --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v3
```

### Performance Testing
```python
import pytest
import time

def test_large_document_processing_performance(large_pdf_fixture):
    """Ensure large documents process within acceptable time."""
    start_time = time.time()
    
    # Process document
    result = process_document(large_pdf_fixture)
    
    processing_time = time.time() - start_time
    
    # Should process 100MB document in under 60 seconds
    assert processing_time < 60
    assert result.passages_count > 0
```

## Test Organization

### Test Naming Conventions
```python
# Unit tests
def test_function_name_expected_behavior():
    """Test that function does what it should."""

def test_function_name_error_condition():
    """Test that function handles errors correctly."""

# Integration tests  
def test_workflow_name_success_case():
    """Test successful completion of workflow."""

def test_workflow_name_failure_recovery():
    """Test workflow handles failures gracefully."""
```

### Test Structure (AAA Pattern)
```python
def test_document_chunking_preserves_spans():
    # Arrange
    document_text = "This is a test document with multiple sentences."
    chunker = DocumentChunker(chunk_size=20, overlap=5)
    
    # Act
    chunks = chunker.chunk_text(document_text)
    
    # Assert
    for chunk in chunks:
        extracted = document_text[chunk.span_start:chunk.span_end]
        assert extracted == chunk.text
```

## Mock and Stub Strategy

### External Dependencies
```python
@pytest.fixture
def mock_tesseract():
    """Mock Tesseract OCR for testing."""
    with patch('app.ingest.ocr.pytesseract.image_to_string') as mock:
        mock.return_value = "OCR extracted text"
        yield mock

@pytest.fixture  
def mock_openai():
    """Mock OpenAI API for LLM tests."""
    with patch('openai.ChatCompletion.create') as mock:
        mock.return_value = {
            "choices": [{"message": {"content": "Mocked LLM response"}}]
        }
        yield mock
```

### Database Mocking
```python
@pytest.fixture
def mock_db_session():
    """Mock database session for unit tests."""
    session = MagicMock()
    session.query.return_value = session
    session.filter.return_value = session
    session.first.return_value = None
    return session
```

## Test Data Management

### Deterministic Testing
```python
def test_passage_generation_deterministic(sample_pdf_bytes):
    """Test that same input produces same passages."""
    parser = PDFParser()
    chunker = DocumentChunker(chunk_size=100, overlap=20)
    
    # Parse document twice
    result1 = parser.parse(BytesIO(sample_pdf_bytes))
    chunks1 = chunker.chunk_text(result1.text)
    
    result2 = parser.parse(BytesIO(sample_pdf_bytes))  
    chunks2 = chunker.chunk_text(result2.text)
    
    # Should produce identical results
    assert len(chunks1) == len(chunks2)
    for c1, c2 in zip(chunks1, chunks2):
        assert c1.text == c2.text
        assert c1.span_start == c2.span_start
        assert c1.span_end == c2.span_end
```

### Test Data Seeding
```python
def seed_test_database(db_session):
    """Seed database with consistent test data."""
    documents = [
        Document(
            filename="test1.pdf",
            mime="application/pdf", 
            hash_sha256="hash1",
            source_type="STATE_DISCOVERY"
        ),
        Document(
            filename="test2.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            hash_sha256="hash2", 
            source_type="INVESTIGATION"
        )
    ]
    
    for doc in documents:
        db_session.add(doc)
    db_session.commit()
    
    return documents
```

## Coverage Requirements

### Coverage Targets
- **Unit Tests**: 70% minimum, 80% target
- **Integration Tests**: Critical paths covered
- **Overall**: 75% minimum for production releases

### Coverage Configuration
```toml
[tool.coverage.run]
source = ["app"]
omit = [
    "*/tests/*",
    "*/migrations/*",
    "*/venv/*"
]

[tool.coverage.report]
precision = 2
show_missing = true
skip_covered = false
fail_under = 70

[tool.coverage.html]
directory = "htmlcov"
```

### Coverage Analysis
```bash
# Generate detailed coverage report
poetry run coverage html

# Check specific modules
poetry run coverage report --show-missing app/ingest/

# Identify untested lines
poetry run coverage report --skip-covered
```

## Quality Gates

### Pre-commit Hooks
```yaml
repos:
  - repo: local
    hooks:
      - id: tests
        name: tests
        entry: poetry run pytest tests/unit/
        language: system
        pass_filenames: false
        always_run: true
```

### CI/CD Gates
- All tests must pass
- Coverage must meet minimum threshold
- No security vulnerabilities in dependencies
- Code formatting and linting checks pass

## Test Maintenance

### Keeping Tests Green
- Run tests before every commit
- Fix broken tests immediately
- Review test failures in CI/CD
- Regular test suite maintenance

### Test Refactoring
- Extract common test utilities
- Consolidate duplicate fixture code
- Update tests when requirements change
- Remove obsolete tests

### Performance Monitoring
- Track test execution time
- Identify slow tests for optimization
- Balance thoroughness vs speed
- Parallel test execution where possible

## Phase 3 Testing: Chat and Admin Endpoints

### Chat Functionality Tests

**Golden File Testing**:
```bash
# Run chat integration tests against golden data
cd backend
python -m pytest tests/integration/test_chat_loop.py -v

# Test specific golden query
python -m pytest tests/integration/test_chat_loop.py::test_chat_returns_grounded_answers -v
```

**Chat Test Structure**:
- **Golden file**: `tests/fixtures/golden/chat.json` contains expected responses
- **Integration tests**: Full end-to-end chat flow with real API
- **Unit tests**: Individual component testing (composer, retrieval, citations)
- **Property tests**: Citation span bounds and quote length validation

**Switching LLM Adapters**:
```bash
# Use deterministic stub (default for tests)
export USE_OLLAMA=false
python -m pytest tests/integration/test_chat_loop.py

# Use Ollama adapter (requires Ollama running)
export USE_OLLAMA=true
export OLLAMA_MODEL=llama2
python -m pytest tests/integration/test_chat_loop.py
```

### Admin Resolution Tests

**Admin Endpoint Tests**:
```bash
# Test fact resolution actions
python -m pytest tests/unit/test_admin_endpoint.py -v

# Test audit trail functionality
python -m pytest tests/integration/ -k audit -v
```

**Admin Test Categories**:
- **Resolution actions**: accept, reject, edit, merge
- **Audit logging**: Full trail with timestamps and user context
- **Validation**: Input validation and error handling
- **Authorization**: Future authentication and role checks

### Chat Component Testing

**Citation Validation**:
```bash
# Run citation invariant tests
python -m pytest tests/unit/test_citation_invariants.py -v

# Property-based citation testing
python -m pytest tests/property/test_citation_spans.py -v
```

**Reasoning Graph Testing**:
```bash
# Test graph structure validation
python -m pytest tests/unit/test_reasoning_graph_shape.py -v
```

**Answer Composition Testing**:
```bash
# Test evidence evaluation and refusal logic
python -m pytest tests/unit/test_chat_answer_selection.py -v
```

### Chat Test Data

**Golden Chat Responses**:
The file `tests/fixtures/golden/chat.json` contains deterministic test cases:
- "When did the alleged offense occur?" → March 4, 2024 at 1:43 AM
- "When was the charging document filed?" → March 9, 2024  
- "When was the letter sent?" → April 2, 2024

**Test Documents**:
Located in `tests/fixtures/documents/`:
- `charging_doc.txt`: Legal charging document
- `police_report.txt`: Police incident report
- `letter.txt`: Attorney correspondence
- `call_log.csv`: Phone call records
- `defense_memo.txt`: Defense strategy memo

### Test Execution Commands

**Chat-Specific Tests**:
```bash
# All chat tests
python -m pytest -k chat -v

# Just integration tests
python -m pytest tests/integration/test_chat_loop.py -v

# Just citation validation
python -m pytest tests/unit/test_citation_invariants.py -v

# Just reasoning graph tests  
python -m pytest tests/unit/test_reasoning_graph_shape.py -v
```

**Admin-Specific Tests**:
```bash
# All admin tests
python -m pytest -k admin -v

# Fact resolution tests
python -m pytest tests/unit/test_admin_endpoint.py -v
```

**Full Test Suite**:
```bash
# Run all Phase 3 tests
make test-phase3

# Or manually:
python -m pytest tests/unit/test_chat* tests/unit/test_admin* tests/integration/test_chat_loop.py -v
```

This comprehensive testing strategy ensures FactualLM maintains high quality and reliability throughout development and deployment, with specific focus on chat grounding, citation accuracy, and administrative audit trails.