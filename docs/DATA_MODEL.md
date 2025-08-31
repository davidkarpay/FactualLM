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

## Phase 2: Fact Extraction (Current)

### Entity Table

Extracted entities with canonicalization support.

```sql
CREATE TABLE entities (
    id INTEGER PRIMARY KEY,
    type ENUM('PERSON', 'ORG', 'LOCATION', 'OBJECT', 'MONEY', 'OTHER') NOT NULL,
    value VARCHAR(255) NOT NULL,
    canonical_id INTEGER REFERENCES entities(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_entities_type ON entities(type);
CREATE INDEX idx_entities_value ON entities(value);
CREATE INDEX idx_entities_canonical_id ON entities(canonical_id);
```

**Entity Types**:
- `PERSON`: John Smith, Officer Wilson, District Attorney Sarah Johnson
- `ORG`: Police Department, District Attorney's Office, Superior Court
- `LOCATION`: 123 Main Street, Los Angeles County, Superior Court
- `OBJECT`: purse, vehicle, evidence
- `MONEY`: $500, $1000
- `OTHER`: Case numbers, report numbers, other identifiers

**Entity Normalization**: All entities are normalized (lowercase, punctuation removed) for canonicalization.

**Entity Example**:
```json
{
    "id": 501,
    "type": "PERSON",
    "value": "John Smith",
    "canonical_id": null,
    "created_at": "2024-03-15T14:30:00Z"
}
```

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
    source_type ENUM('STATE_DISCOVERY', 'INVESTIGATION', 'DEFENSE_INTERNAL') NOT NULL,
    created_via ENUM('EXTRACTOR', 'HUMAN_REVIEW') DEFAULT 'EXTRACTOR',
    provenance_json JSON DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_facts_predicate ON facts(predicate);
CREATE INDEX idx_facts_confidence ON facts(confidence);
CREATE INDEX idx_facts_source_type ON facts(source_type);
```

**Fact Predicates**:
- `charged_with`: Person charged with offense
- `filed_by`: Document filed by person/organization
- `represents`: Attorney represents client
- `victim_of`: Person is victim of crime
- `occurred_at`: Event occurred at location

**Fact Examples**:
```json
{
    "id": 1001,
    "predicate": "charged_with",
    "subject_entity_id": 501,  // John Smith
    "object_entity_id": null,  // "Theft in the Second Degree" (not entity)
    "object_entity": "Theft in the Second Degree",
    "attributes": {
        "case_number": "CR-2024-001234",
        "incident_date": "2024-03-04"
    },
    "confidence": 0.95,
    "source_type": "STATE_DISCOVERY",
    "created_via": "EXTRACTOR",
    "provenance": [
        {
            "document_id": "charging_doc.txt",
            "page": 1,
            "span_start": 102,
            "span_end": 180,
            "quote": "The defendant John Smith is hereby charged with the following offense"
        }
    ]
}
```

### Event Table

Timeline events derived from temporal patterns.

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
    source_type ENUM('STATE_DISCOVERY', 'INVESTIGATION', 'DEFENSE_INTERNAL') NOT NULL,
    provenance_json JSON DEFAULT '[]',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_events_time_start ON events(time_start);
CREATE INDEX idx_events_time_end ON events(time_end);
CREATE INDEX idx_events_label ON events(label);
CREATE INDEX idx_events_confidence ON events(confidence);
CREATE INDEX idx_events_source_type ON events(source_type);
```

**Event Labels**:
- `Theft Incident`: Criminal incident
- `Charging Document Filed`: Legal filing
- `Letter Sent`: Communication
- `Police Response`: Law enforcement action

**Event Example**:
```json
{
    "id": 2001,
    "label": "Theft Incident",
    "time_start": "2024-03-04T01:43:00",
    "time_end": null,
    "actors": ["John Smith", "Jane Doe"],
    "location": "123 Main Street, Los Angeles, CA 90210",
    "derived_fact_ids": [],
    "confidence": 0.95,
    "source_type": "STATE_DISCOVERY",
    "provenance": [
        {
            "document_id": "police_report.txt",
            "page": 1,
            "span_start": 156,
            "span_end": 193,
            "quote": "On March 4, 2024 at 1:43 AM, officers"
        }
    ]
}
```

## Phase 3: Grounded Chat (Current)

### Reasoning Graph Schema

Reasoning graphs show evidence relationships in chat responses, forming directed acyclic graphs (DAGs) that trace from passages through facts to events.

**Graph Structure**:
```json
{
  "nodes": [
    {
      "id": "p:{passage_id}",
      "type": "passage",
      "label": "Brief description of passage content"
    },
    {
      "id": "f:{fact_id}",
      "type": "fact", 
      "label": "Fact predicate and key entities"
    },
    {
      "id": "e:{event_id}",
      "type": "event",
      "label": "Event description with timestamp"
    }
  ],
  "edges": [
    {
      "from": "p:{passage_id}",
      "to": "f:{fact_id}"
    },
    {
      "from": "f:{fact_id}",
      "to": "e:{event_id}"
    }
  ]
}
```

**Node Types**:
- **passage**: Source text passages from documents
- **fact**: Extracted structured facts (predicates + entities)
- **event**: Timeline events with temporal information

**Graph Invariants**:
- All node IDs must be unique within the graph
- All edge endpoints must reference existing node IDs
- Graph must form a DAG (no cycles allowed)
- Node types restricted to {passage, fact, event}
- Edges typically flow: passage → fact → event

**Node ID Format**:
- Passages: `p:{passage_id}` (e.g., "p:123")
- Facts: `f:{fact_id}` (e.g., "f:42")  
- Events: `e:{event_id}` (e.g., "e:7")

### Audit Trail Table

Administrative actions tracking for compliance and accountability.

```sql
CREATE TABLE audit_log (
    id INTEGER PRIMARY KEY,
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    user_id VARCHAR(100),
    action VARCHAR(100) NOT NULL,
    resource_type VARCHAR(50) NOT NULL,
    resource_id INTEGER NOT NULL,
    old_values JSON,
    new_values JSON,
    ip_address VARCHAR(50),
    user_agent VARCHAR(255)
);

CREATE INDEX idx_audit_timestamp ON audit_log(timestamp);
CREATE INDEX idx_audit_resource ON audit_log(resource_type, resource_id);
```

**Audit Actions**:
- **accept**: Mark fact as verified (confidence = 1.0)
- **reject**: Mark fact as invalid (confidence = 0.0)
- **edit**: Modify fact properties
- **merge**: Combine facts and mark duplicate

**Compliance Features**:
- Full before/after state capture
- User and IP tracking for accountability  
- Immutable audit trail (append-only)
- Timestamp precision for legal requirements

### Chat Session Table (Future)

```sql
CREATE TABLE chat_sessions (
    id INTEGER PRIMARY KEY,
    session_id VARCHAR(100) UNIQUE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Chat Message Table (Future)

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

## Data Relationships

```
Documents (1) ←→ (N) Passages
    ↓ (M:N)
Facts (N) ←→ (N) Entities (via subject/object)
    ↓ (M:N)
Events (independent extraction from text)
    ↓ (M:N)
Documents ←→ Facts/Events (via association tables)
```

### Association Tables

```sql
-- Many-to-many: Facts can reference multiple documents
CREATE TABLE fact_documents (
    fact_id INTEGER REFERENCES facts(id),
    document_id INTEGER REFERENCES documents(id),
    PRIMARY KEY (fact_id, document_id)
);

-- Many-to-many: Events can reference multiple documents
CREATE TABLE event_documents (
    event_id INTEGER REFERENCES events(id),
    document_id INTEGER REFERENCES documents(id),
    PRIMARY KEY (event_id, document_id)
);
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