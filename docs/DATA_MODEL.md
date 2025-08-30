# FactualLM Data Model

## Overview

The FactualLM data model is designed to support fact-focused document discovery with precise provenance tracking. The model evolves through three phases, with each phase building upon the previous foundation.

## Phase 1: Document Ingestion (Current)

### Document Table

Core metadata for ingested documents.

```sql
CREATE TABLE documents (
    id INTEGER PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    mime VARCHAR(100) NOT NULL,
    hash_sha256 VARCHAR(64) UNIQUE NOT NULL,
    pages INTEGER DEFAULT 1,
    source_type VARCHAR(50) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    meta JSON DEFAULT '{}'
);

CREATE INDEX idx_documents_hash ON documents(hash_sha256);
CREATE INDEX idx_documents_source_type ON documents(source_type);
CREATE INDEX idx_documents_uploaded_at ON documents(uploaded_at);
```

**Fields**:
- `id`: Primary key
- `filename`: Original filename (display purposes)
- `mime`: MIME type for parser selection
- `hash_sha256`: SHA256 hash for deduplication
- `pages`: Number of pages (PDF) or logical pages
- `source_type`: One of `STATE_DISCOVERY`, `INVESTIGATION`, `DEFENSE_INTERNAL`
- `uploaded_at`: Upload timestamp
- `meta`: JSON metadata from parser (title, author, etc.)

**Example**:
```json
{
    "id": 1,
    "filename": "police_report.pdf",
    "mime": "application/pdf",
    "hash_sha256": "a1b2c3...",
    "pages": 12,
    "source_type": "STATE_DISCOVERY",
    "uploaded_at": "2024-01-15T10:30:00Z",
    "meta": {
        "title": "Police Incident Report",
        "author": "Officer Smith",
        "creation_date": "2024-01-10",
        "pdf_version": "1.4"
    }
}
```

### Passage Table

Chunked text segments with precise provenance.

```sql
CREATE TABLE passages (
    id INTEGER PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    page INTEGER NOT NULL,
    span_start INTEGER NOT NULL,
    span_end INTEGER NOT NULL,
    text TEXT NOT NULL,
    bbox_json JSON,
    chunk_id VARCHAR(100),
    embedding JSON
);

CREATE INDEX idx_passages_document_id ON passages(document_id);
CREATE INDEX idx_passages_chunk_id ON passages(chunk_id);
CREATE INDEX idx_passages_text ON passages(text) WHERE length(text) < 1000;
```

**Fields**:
- `id`: Primary key
- `document_id`: Foreign key to documents table
- `page`: Page number in original document
- `span_start`: Character offset start in original text
- `span_end`: Character offset end in original text
- `text`: Extracted text content
- `bbox_json`: Bounding box coordinates for PDFs
- `chunk_id`: Unique identifier for this chunk
- `embedding`: Vector embedding for semantic search (JSON array)

**Span Invariant**: 
```python
# This must always be true:
assert passage.text == original_document_text[passage.span_start:passage.span_end]
```

**Example**:
```json
{
    "id": 101,
    "document_id": 1,
    "page": 2,
    "span_start": 1450,
    "span_end": 1950,
    "text": "At approximately 10:30 PM on January 10, 2024, Officer Smith responded to a domestic disturbance call at 123 Main Street. Upon arrival, the officer observed...",
    "bbox_json": {
        "x": 72,
        "y": 400,
        "width": 468,
        "height": 120
    },
    "chunk_id": "1_2_0"
}
```

### Source Types

**STATE_DISCOVERY**: Documents provided by the state in discovery
- Police reports
- Evidence inventories  
- Witness statements
- Laboratory reports

**INVESTIGATION**: Materials gathered during investigation
- Interview transcripts
- Surveillance reports
- Expert analyses
- Background checks

**DEFENSE_INTERNAL**: Internal defense team documents
- Strategy memos
- Client communications
- Expert witness reports
- Case research

## Phase 2: Fact Extraction (Future)

### Entity Table

Extracted entities with canonicalization support.

```sql
CREATE TABLE entities (
    id INTEGER PRIMARY KEY,
    type VARCHAR(50) NOT NULL,
    value VARCHAR(255) NOT NULL,
    canonical_id INTEGER REFERENCES entities(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_entities_type_value ON entities(type, value);
CREATE INDEX idx_entities_canonical_id ON entities(canonical_id);
```

**Entity Types**:
- `PERSON`: John Doe, Officer Smith
- `ORGANIZATION`: Police Department, ABC Corporation
- `LOCATION`: 123 Main Street, City Hall
- `DATE`: 2024-01-10, January 10th
- `TIME`: 10:30 PM, morning
- `AMOUNT`: $500, 25 grams
- `VEHICLE`: Blue Honda Civic, License ABC123
- `DOCUMENT`: Case #12345, Report R-2024-001

### Fact Table

Discrete facts with provenance tracking.

```sql
CREATE TABLE facts (
    id INTEGER PRIMARY KEY,
    predicate VARCHAR(255) NOT NULL,
    subject_entity_id INTEGER REFERENCES entities(id),
    object_entity_id INTEGER REFERENCES entities(id),
    attributes_json JSON DEFAULT '{}',
    confidence FLOAT DEFAULT 1.0,
    source_type VARCHAR(50) NOT NULL,
    created_via VARCHAR(50) DEFAULT 'extraction',
    provenance_json JSON DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_facts_predicate ON facts(predicate);
CREATE INDEX idx_facts_confidence ON facts(confidence);
CREATE INDEX idx_facts_source_type ON facts(source_type);
```

**Fact Examples**:
```json
{
    "id": 1001,
    "predicate": "responded_to_call",
    "subject_entity_id": 501,  // Officer Smith
    "object_entity_id": 502,   // 123 Main Street
    "attributes": {
        "time": "2024-01-10T22:30:00",
        "call_type": "domestic_disturbance"
    },
    "confidence": 0.95,
    "source_type": "STATE_DISCOVERY",
    "created_via": "spacy_extraction",
    "provenance": [
        {
            "document_id": 1,
            "passage_id": 101,
            "span_start": 1450,
            "span_end": 1550,
            "quote": "Officer Smith responded to a domestic disturbance call at 123 Main Street"
        }
    ]
}
```

### Event Table

Timeline events derived from facts.

```sql
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    label VARCHAR(255) NOT NULL,
    time_start TIMESTAMP NOT NULL,
    time_end TIMESTAMP,
    actors_json JSON DEFAULT '[]',
    location VARCHAR(255),
    derived_fact_ids JSON DEFAULT '[]',
    confidence FLOAT DEFAULT 1.0,
    source_type VARCHAR(50) NOT NULL,
    provenance_json JSON DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_time_start ON events(time_start);
CREATE INDEX idx_events_confidence ON events(confidence);
CREATE INDEX idx_events_source_type ON events(source_type);
```

**Event Example**:
```json
{
    "id": 2001,
    "label": "Police Response to Domestic Call",
    "time_start": "2024-01-10T22:30:00",
    "time_end": "2024-01-10T23:45:00",
    "actors": ["Officer Smith", "Dispatcher Jones"],
    "location": "123 Main Street",
    "derived_fact_ids": [1001, 1002, 1003],
    "confidence": 0.92,
    "source_type": "STATE_DISCOVERY",
    "provenance": [
        {
            "document_id": 1,
            "passages": [101, 102, 103],
            "supporting_facts": [1001, 1002, 1003]
        }
    ]
}
```

## Phase 3: Grounded Chat (Future)

### Chat Session Table

```sql
CREATE TABLE chat_sessions (
    id INTEGER PRIMARY KEY,
    session_id VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Chat Message Table

```sql
CREATE TABLE chat_messages (
    id INTEGER PRIMARY KEY,
    session_id VARCHAR(100) NOT NULL REFERENCES chat_sessions(session_id),
    role VARCHAR(20) NOT NULL, -- 'user' or 'assistant'
    content TEXT NOT NULL,
    citations_json JSON DEFAULT '[]',
    reasoning_graph_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Admin Review Table

```sql
CREATE TABLE fact_reviews (
    id INTEGER PRIMARY KEY,
    fact_id INTEGER NOT NULL REFERENCES facts(id),
    reviewer_id VARCHAR(100),
    action VARCHAR(20) NOT NULL, -- 'accept', 'reject', 'edit', 'merge'
    notes TEXT,
    original_data JSON,
    reviewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Data Relationships

```
Documents (1) ←→ (N) Passages
    ↓
Facts (N) ←→ (N) Entities (via subject/object)
    ↓
Events (1) ←→ (N) Facts (via derived_fact_ids)
    ↓
Chat Citations → Facts/Passages/Events
```

## Data Integrity Rules

### Referential Integrity
- Passages must reference valid documents
- Facts must reference valid entities (if not null)
- Events must reference valid fact IDs

### Business Rules
- Passage spans must be within document text bounds
- Entity canonical_id must not create cycles
- Event time_start must be ≤ time_end
- Source types must be from approved list
- Confidence scores must be between 0.0 and 1.0

### Audit Trail
- All tables include created_at timestamps
- Fact reviews maintain original_data snapshots
- Provenance JSON preserves full extraction context

## Query Patterns

### Find Supporting Evidence
```sql
-- Find all passages supporting a specific fact
SELECT p.text, p.page, d.filename
FROM passages p
JOIN documents d ON p.document_id = d.id
JOIN facts f ON JSON_EXTRACT(f.provenance_json, '$[0].passage_id') = p.id
WHERE f.id = ?
```

### Timeline Query
```sql
-- Get chronological events with confidence filtering
SELECT e.label, e.time_start, e.actors_json, e.confidence
FROM events e
WHERE e.confidence >= 0.8
  AND e.time_start BETWEEN ? AND ?
ORDER BY e.time_start ASC
```

### Cross-Reference Facts
```sql
-- Find facts involving the same entities
SELECT f1.predicate, f2.predicate, e.value as shared_entity
FROM facts f1
JOIN facts f2 ON f1.subject_entity_id = f2.object_entity_id
JOIN entities e ON e.id = f1.subject_entity_id
WHERE f1.id != f2.id
```

## Migration Strategy

### Phase 1 → Phase 2
- Add new tables for entities, facts, events
- Backfill entities from existing passages using NER
- Generate facts from structured data in passages
- Maintain backward compatibility with Phase 1 API

### Phase 2 → Phase 3
- Add chat and review tables
- Implement vector search indexes
- Add LLM integration tables
- Extend provenance to include chat citations

## Performance Optimization

### Indexes
- Primary keys and foreign keys indexed by default
- Text search indexes on passage.text (limited length)
- Composite indexes for common query patterns
- JSON indexes for frequently queried JSON fields

### Partitioning (Future)
- Partition passages by document_id for large datasets
- Partition events by time ranges for timeline queries
- Archive old chat sessions to separate tables

### Caching
- Cache frequently accessed document metadata
- Cache entity canonicalization mappings
- Cache compiled fact extraction rules
- Cache vector embeddings for passages