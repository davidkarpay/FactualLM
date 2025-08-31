#!/usr/bin/env python3
"""
Seed demo data for FactualLM.

Creates 5 documents with canonical events and facts for demonstration.
Ensures citeable spans align with golden quotes for reliable demos.
"""
import os
import sys
from datetime import datetime
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.database import Base
from app.db.models import Document, Event, Passage, Fact
from app.core.config import settings


def get_db_url():
    """Get database URL from environment or settings."""
    return os.getenv("DATABASE_URL", settings.DATABASE_URL)


def create_demo_data(db):
    """Create canonical demo data."""
    print("Creating demo documents...")
    
    # Document 1: Police Report
    police_report = Document(
        id="police_report_001",
        filename="police_report.pdf",
        mime="application/pdf",
        hash_sha256="hash_police_001",
        pages=3,
        source_type="STATE_DISCOVERY",
        uploaded_at=datetime.utcnow(),
        meta={"case_number": "2024-CR-1234"}
    )
    db.add(police_report)
    
    # Document 2: Charging Document
    charging_doc = Document(
        id="charging_doc_001",
        filename="charging_document.pdf",
        mime="application/pdf",
        hash_sha256="hash_charging_001",
        pages=2,
        source_type="STATE_DISCOVERY",
        uploaded_at=datetime.utcnow(),
        meta={"case_number": "2024-CR-1234"}
    )
    db.add(charging_doc)
    
    # Document 3: Defense Memo
    defense_memo = Document(
        id="defense_memo_001",
        filename="defense_memo.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        hash_sha256="hash_defense_001",
        pages=5,
        source_type="DEFENSE_INTERNAL",
        uploaded_at=datetime.utcnow(),
        meta={"attorney": "Attorney Chen"}
    )
    db.add(defense_memo)
    
    # Document 4: Witness Statement
    witness_stmt = Document(
        id="witness_stmt_001",
        filename="witness_statement.pdf",
        mime="application/pdf",
        hash_sha256="hash_witness_001",
        pages=2,
        source_type="INVESTIGATION",
        uploaded_at=datetime.utcnow(),
        meta={"witness": "Jane Doe"}
    )
    db.add(witness_stmt)
    
    # Document 5: Call Log
    call_log = Document(
        id="call_log_001",
        filename="call_log.csv",
        mime="text/csv",
        hash_sha256="hash_calllog_001",
        pages=1,
        source_type="INVESTIGATION",
        uploaded_at=datetime.utcnow(),
        meta={"duration": "45 pages"}
    )
    db.add(call_log)
    
    db.flush()
    
    print("Creating passages with canonical quotes...")
    
    # Canonical Passage 1: Theft incident timing
    p1 = Passage(
        id="passage_p001",
        document_id=police_report.id,
        page=1,
        span_start=150,
        span_end=350,
        text="On March 4, 2024 at 1:43 AM, officers responded to a theft report at 123 Main Street. The defendant, John Smith, was observed by Officer Wilson taking merchandise valued at $500 from the store.",
        embedding_ada002=[0.1] * 1536,
        meta={}
    )
    db.add(p1)
    
    # Canonical Passage 2: Charging date
    p2 = Passage(
        id="passage_p002",
        document_id=charging_doc.id,
        page=1,
        span_start=100,
        span_end=250,
        text="The State hereby charges the defendant with theft in the third degree. This information was filed on March 9, 2024 by Assistant State's Attorney Morgan.",
        embedding_ada002=[0.2] * 1536,
        meta={}
    )
    db.add(p2)
    
    # Canonical Passage 3: Defense analysis
    p3 = Passage(
        id="passage_p003",
        document_id=defense_memo.id,
        page=2,
        span_start=200,
        span_end=450,
        text="Attorney Chen's analysis: The prosecution's case relies heavily on Officer Wilson's testimony. However, video evidence from the store's security camera shows inconsistencies in the timeline presented.",
        embedding_ada002=[0.3] * 1536,
        meta={}
    )
    db.add(p3)
    
    # Canonical Passage 4: Witness account
    p4 = Passage(
        id="passage_p004",
        document_id=witness_stmt.id,
        page=1,
        span_start=50,
        span_end=300,
        text="I, Jane Doe, was present at the store on March 4, 2024. I saw a person matching the defendant's description near the electronics section around 1:30 AM, but did not witness any theft occurring.",
        embedding_ada002=[0.4] * 1536,
        meta={}
    )
    db.add(p4)
    
    # Canonical Passage 5: Call records
    p5 = Passage(
        id="passage_p005",
        document_id=call_log.id,
        page=1,
        span_start=0,
        span_end=150,
        text="Call Log Entry: March 4, 2024, 01:45 AM - 911 call from store manager reporting theft. Caller identified suspect as white male, approximately 30 years old.",
        embedding_ada002=[0.5] * 1536,
        meta={}
    )
    db.add(p5)
    
    print("Creating timeline events...")
    
    # Event 1: Theft Incident
    e1 = Event(
        label="Theft Incident Reported",
        time_start=datetime(2024, 3, 4, 1, 43),
        actors_json=["John Smith", "Officer Wilson"],
        location="123 Main Street",
        derived_fact_ids=[],
        confidence=0.95,
        source_type="STATE_DISCOVERY",
        provenance_json=[{
            "document_id": police_report.id,
            "page": 1,
            "span_start": 150,
            "span_end": 350,
            "quote": "On March 4, 2024 at 1:43 AM, officers responded to a theft report"
        }]
    )
    db.add(e1)
    
    # Event 2: Charging Document Filed
    e2 = Event(
        label="Charging Document Filed",
        time_start=datetime(2024, 3, 9),
        actors_json=["ASA Morgan"],
        location="County Courthouse",
        derived_fact_ids=[],
        confidence=0.9,
        source_type="STATE_DISCOVERY",
        provenance_json=[{
            "document_id": charging_doc.id,
            "page": 1,
            "span_start": 100,
            "span_end": 250,
            "quote": "This information was filed on March 9, 2024"
        }]
    )
    db.add(e2)
    
    # Event 3: Defense Review
    e3 = Event(
        label="Defense Team Review",
        time_start=datetime(2024, 3, 15),
        actors_json=["Attorney Chen"],
        location="Law Office",
        derived_fact_ids=[],
        confidence=0.85,
        source_type="DEFENSE_INTERNAL",
        provenance_json=[{
            "document_id": defense_memo.id,
            "page": 2,
            "span_start": 200,
            "span_end": 450,
            "quote": "Attorney Chen's analysis"
        }]
    )
    db.add(e3)
    
    # Event 4: Witness Statement
    e4 = Event(
        label="Witness Statement Recorded",
        time_start=datetime(2024, 3, 10),
        actors_json=["Jane Doe"],
        location="Police Station",
        derived_fact_ids=[],
        confidence=0.8,
        source_type="INVESTIGATION",
        provenance_json=[{
            "document_id": witness_stmt.id,
            "page": 1,
            "span_start": 50,
            "span_end": 300,
            "quote": "I, Jane Doe, was present at the store on March 4, 2024"
        }]
    )
    db.add(e4)
    
    # Event 5: 911 Call
    e5 = Event(
        label="911 Call Received",
        time_start=datetime(2024, 3, 4, 1, 45),
        actors_json=["Store Manager"],
        location="123 Main Street",
        derived_fact_ids=[],
        confidence=0.95,
        source_type="INVESTIGATION",
        provenance_json=[{
            "document_id": call_log.id,
            "page": 1,
            "span_start": 0,
            "span_end": 150,
            "quote": "March 4, 2024, 01:45 AM - 911 call from store manager"
        }]
    )
    db.add(e5)
    
    print("Creating facts...")
    
    # Fact 1: Defendant charged with theft
    f1 = Fact(
        claim="Defendant John Smith was charged with theft on March 9, 2024",
        confidence=0.95,
        reasoning="Extracted from official charging document",
        provenance_json=[{
            "document_id": charging_doc.id,
            "page": 1,
            "span_start": 100,
            "span_end": 250,
            "quote": "The State hereby charges the defendant with theft"
        }]
    )
    db.add(f1)
    
    # Fact 2: Incident timing
    f2 = Fact(
        claim="The alleged theft occurred at 1:43 AM on March 4, 2024",
        confidence=0.9,
        reasoning="Police report timestamp",
        provenance_json=[{
            "document_id": police_report.id,
            "page": 1,
            "span_start": 150,
            "span_end": 200,
            "quote": "On March 4, 2024 at 1:43 AM"
        }]
    )
    db.add(f2)
    
    # Fact 3: Value of merchandise
    f3 = Fact(
        claim="The merchandise allegedly stolen was valued at $500",
        confidence=0.85,
        reasoning="Police report details",
        provenance_json=[{
            "document_id": police_report.id,
            "page": 1,
            "span_start": 280,
            "span_end": 350,
            "quote": "merchandise valued at $500"
        }]
    )
    db.add(f3)
    
    # Fact 4: Video evidence exists
    f4 = Fact(
        claim="Security camera footage exists with timeline inconsistencies",
        confidence=0.8,
        reasoning="Defense memo analysis",
        provenance_json=[{
            "document_id": defense_memo.id,
            "page": 2,
            "span_start": 350,
            "span_end": 450,
            "quote": "video evidence from the store's security camera shows inconsistencies"
        }]
    )
    db.add(f4)
    
    # Fact 5: Witness did not see theft
    f5 = Fact(
        claim="Witness Jane Doe did not observe the theft occurring",
        confidence=0.85,
        reasoning="Witness statement",
        provenance_json=[{
            "document_id": witness_stmt.id,
            "page": 1,
            "span_start": 250,
            "span_end": 300,
            "quote": "did not witness any theft occurring"
        }]
    )
    db.add(f5)
    
    db.commit()
    print("Demo data created successfully!")


def main():
    """Main entry point."""
    print("FactualLM Demo Data Seeder")
    print("==========================")
    
    # Get database URL
    db_url = get_db_url()
    print(f"Database: {db_url.split('@')[1] if '@' in db_url else db_url}")
    
    # Create engine and session
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    
    # Check if we should clear existing data
    db = SessionLocal()
    try:
        # Count existing documents
        from sqlalchemy import func
        doc_count = db.query(func.count(Document.id)).scalar()
        
        if doc_count > 0:
            print(f"Found {doc_count} existing documents.")
            response = input("Clear existing data? (y/N): ")
            if response.lower() == 'y':
                print("Clearing existing data...")
                db.query(Fact).delete()
                db.query(Event).delete()
                db.query(Passage).delete()
                db.query(Document).delete()
                db.commit()
                print("Existing data cleared.")
        
        # Create demo data
        create_demo_data(db)
        
        # Print summary
        print("\nSummary:")
        print(f"- Documents: {db.query(func.count(Document.id)).scalar()}")
        print(f"- Passages: {db.query(func.count(Passage.id)).scalar()}")
        print(f"- Events: {db.query(func.count(Event.id)).scalar()}")
        print(f"- Facts: {db.query(func.count(Fact.id)).scalar()}")
        
        print("\n✓ Demo data seeded successfully!")
        print("\nCanonical questions to try:")
        print("1. When was the defendant charged with theft?")
        print("   Expected: March 9, 2024")
        print("\n2. Who was involved in the March 4 incident?")
        print("   Expected: John Smith, Officer Wilson")
        print("\n3. What evidence supports the charging document?")
        print("   Expected: Police report, witness statements, etc.")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        return 1
    finally:
        db.close()
    
    return 0


if __name__ == "__main__":
    sys.exit(main())