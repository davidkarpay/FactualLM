# FactualLM Demo Guide

## Quick Start

Run the complete demo with a single command:

```bash
make demo
```

This will:
1. Build Docker images
2. Start all services
3. Run database migrations
4. Seed demo data
5. Display access URLs and example queries

## Manual Setup

If you prefer step-by-step control:

```bash
# Build images
make build

# Start services
docker-compose up -d

# Wait for services
bash scripts/ci_smoke.sh

# Run migrations
docker-compose exec backend alembic upgrade head

# Seed demo data
docker-compose exec backend python scripts/seed_demo.py
```

## Access Points

- **Frontend UI**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Database**: postgresql://localhost:5432/factuallm

## Demo Walkthrough

### 1. Document Upload & Processing

The demo data includes 5 pre-seeded documents:
- `police_report.pdf` - Initial incident report
- `charging_document.pdf` - Official charges filed
- `defense_memo.docx` - Defense team analysis
- `witness_statement.pdf` - Witness account
- `call_log.csv` - 911 call records

Navigate to the Documents tab to see all ingested documents.

### 2. Timeline Exploration

Click the **Timeline** tab to see chronological events:

1. **March 4, 2024 1:43 AM** - Theft Incident Reported
2. **March 4, 2024 1:45 AM** - 911 Call Received
3. **March 9, 2024** - Charging Document Filed
4. **March 10, 2024** - Witness Statement Recorded
5. **March 15, 2024** - Defense Team Review

#### Filter Demo
Try these filters:
- **Source Type**: STATE_DISCOVERY
- **Date Range**: March 1-10, 2024
- **Actor Search**: "Officer Wilson"
- **Confidence**: ≥ 0.9

Click any event to deep-link to the source document with highlighted text.

### 3. Chat Interface

Click the **Chat** tab and try these canonical questions:

#### Question 1: "When was the defendant charged with theft?"
**Expected Answer**: The defendant was charged with theft on March 9, 2024.
**Citations**: Links to charging_document.pdf, page 1

#### Question 2: "Who was involved in the March 4 incident?"
**Expected Answer**: John Smith (defendant) and Officer Wilson were involved in the March 4, 2024 incident at 123 Main Street.
**Citations**: Links to police_report.pdf, page 1

#### Question 3: "What evidence supports the charging document?"
**Expected Answer**: The charging document is supported by the police report from March 4, 2024, reporting merchandise valued at $500 was stolen, and the 911 call from the store manager.
**Citations**: Multiple links to police_report.pdf and call_log.csv

### 4. Reasoning Graph

Each chat response includes an interactive reasoning graph showing:
- **Query Node**: Your original question
- **Evidence Nodes**: Retrieved passages and facts
- **Answer Node**: The synthesized response
- **Citation Links**: Clickable connections to source documents

Use keyboard navigation:
- `Tab` to move between nodes
- `Enter` to expand/collapse details
- `Space` to follow citation links

## API Examples

### Timeline Query
```bash
curl http://localhost:8000/api/v1/timeline?page=1&limit=5&source_type=STATE_DISCOVERY
```

### Chat Query
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "query": "When was the defendant charged with theft?",
    "k": 1
  }'
```

### Health Check
```bash
curl http://localhost:8000/health
```

## Advanced Features

### Custom Seeding

Modify `scripts/seed_demo.py` to add your own documents:

```python
custom_doc = Document(
    filename="your_document.pdf",
    source_type="INVESTIGATION",
    # ... other fields
)
```

### Performance Testing

Test with larger datasets:
```bash
# Generate 1000 events
python scripts/generate_large_dataset.py --events 1000

# Run performance test
make test-e2e
```

### Debugging

View logs:
```bash
# All services
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Frontend only
docker-compose logs -f frontend
```

## Cleanup

Stop and remove all containers:
```bash
make docker-down
```

Remove all data and volumes:
```bash
docker-compose down -v
make clean
```

## Troubleshooting

See [TROUBLESHOOT.md](TROUBLESHOOT.md) for common issues and solutions.

## Next Steps

1. Explore the API documentation at http://localhost:8000/docs
2. Upload your own documents via the UI
3. Customize the chat prompts in `backend/app/chat/composer.py`
4. Extend the timeline filters in `frontend/src/components/Timeline.tsx`
5. Add new entity extractors in `backend/app/extraction/`

## Demo Video Script

For recording demos or presentations:

1. **Opening** (0:00-0:30)
   - Show landing page
   - Briefly explain FactualLM's purpose

2. **Document Management** (0:30-1:00)
   - Show pre-seeded documents
   - Demonstrate upload (optional)

3. **Timeline Navigation** (1:00-2:00)
   - Scroll through events
   - Apply filters
   - Click through to source

4. **Chat Interaction** (2:00-3:00)
   - Ask canonical question #1
   - Show citations and reasoning graph
   - Follow citation to document

5. **Closing** (3:00-3:30)
   - Highlight key benefits
   - Mention extensibility

Total demo time: ~3.5 minutes