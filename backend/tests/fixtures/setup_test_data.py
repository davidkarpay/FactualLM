"""Setup test data for chat integration tests."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import Document, Passage, Event


def setup_chat_test_data(db: Session):
    """
    Create test documents, passages, and events to match golden test data.
    
    This ensures the chat system can retrieve passages that match the golden expectations.
    """
    # Clear existing test data
    db.query(Event).delete()
    db.query(Passage).delete()
    db.query(Document).delete()
    db.commit()
    
    # Create test documents
    police_report = Document(
        filename="police_report.txt",
        mime="text/plain",
        hash_sha256="test_hash_police",
        source_type="POLICE_REPORT"
    )
    
    charging_doc = Document(
        filename="charging_doc.txt",
        mime="text/plain",
        hash_sha256="test_hash_charging",
        source_type="COURT_FILING"
    )
    
    letter_doc = Document(
        filename="letter.txt",
        mime="text/plain",
        hash_sha256="test_hash_letter",
        source_type="CORRESPONDENCE"
    )
    
    db.add_all([police_report, charging_doc, letter_doc])
    db.commit()
    
    # Create passages that match golden data expectations
    
    # Passage for police report
    police_passage = Passage(
        document_id=police_report.id,
        page=1,
        span_start=156,
        span_end=193,
        text="On March 4, 2024 at 1:43 AM, officers responded to a theft incident.",
        chunk_id="p101"
    )
    
    # Passage for charging document
    charging_passage = Passage(
        document_id=charging_doc.id,
        page=1,
        span_start=102,
        span_end=180,
        text="Information filed on March 9, 2024. The defendant is hereby charged with theft.",
        chunk_id="p102"
    )
    
    # Passage for letter
    letter_passage = Passage(
        document_id=letter_doc.id,
        page=1,
        span_start=60,
        span_end=90,
        text="sent on April 2, 2024 regarding the matter",
        chunk_id="p103"
    )
    
    db.add_all([police_passage, charging_passage, letter_passage])
    db.commit()
    
    # Create events that match golden data
    
    # Theft incident event
    theft_event = Event(
        label="Theft Incident",
        time_start=datetime(2024, 3, 4, 1, 43),
        confidence=0.9,
        source_type="STATE_DISCOVERY"
    )
    
    # Charging document filed event
    charging_event = Event(
        label="Charging Document Filed",
        time_start=datetime(2024, 3, 9),
        confidence=0.9,
        source_type="STATE_DISCOVERY"
    )
    
    # Letter sent event
    letter_event = Event(
        label="Letter Sent",
        time_start=datetime(2024, 4, 2),
        confidence=0.9,
        source_type="DEFENSE_INTERVIEW"
    )
    
    db.add_all([theft_event, charging_event, letter_event])
    db.commit()
    
    # Return IDs for reference
    return {
        "passages": {
            "police": police_passage.id,
            "charging": charging_passage.id,
            "letter": letter_passage.id
        },
        "events": {
            "theft": theft_event.id,
            "charging": charging_event.id,
            "letter": letter_event.id
        }
    }