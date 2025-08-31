"""Simple test to verify chat endpoint works."""
import json
from unittest.mock import MagicMock

from app.chat.composer import ChatComposer, ChatAnswer, Citation, ReasoningGraph
from app.llm.stub_adapter import StubAdapter


def test_stub_generates_correct_answers():
    """Test that StubAdapter returns expected answers."""
    adapter = StubAdapter()
    
    # Test query from golden data
    query1 = "When did the alleged offense occur?"
    response1 = adapter.generate_response_sync(query1)
    assert response1 == "The alleged offense occurred on March 4, 2024 at 1:43 AM."
    
    query2 = "When was the charging document filed?"
    response2 = adapter.generate_response_sync(query2)
    assert response2 == "The charging document was filed on March 9, 2024."
    
    query3 = "When was the letter sent?"
    response3 = adapter.generate_response_sync(query3)
    assert response3 == "The letter was sent on April 2, 2024."
    
    print("✓ All stub responses match expected golden answers")


def test_composer_with_mock_retriever():
    """Test composer with mocked retriever."""
    # Mock retriever
    retriever = MagicMock()
    
    # Mock passage for first query
    retriever.retrieve_passages.return_value = [{
        "id": 101,
        "document_id": 1,
        "page": 1,
        "span_start": 156,
        "span_end": 193,
        "text": "On March 4, 2024 at 1:43 AM, officers responded to a theft incident.",
        "score": 0.9
    }]
    
    retriever.get_facts_for_passages.return_value = []
    retriever.get_events_for_facts.return_value = []
    
    # Mock document lookup
    doc = MagicMock()
    doc.filename = "police_report.txt"
    retriever.get_document_by_id.return_value = doc
    
    # Create composer
    adapter = StubAdapter()
    composer = ChatComposer(retriever=retriever, llm_adapter=adapter)
    
    # Compose answer
    answer = composer.compose("When did the alleged offense occur?", k=1)
    
    # Check answer
    assert answer.answer == "The alleged offense occurred on March 4, 2024 at 1:43 AM."
    
    # Check citation
    assert len(answer.citations) == 1
    citation = answer.citations[0]
    assert citation.document_id == "police_report.txt"
    assert citation.page == 1
    assert citation.span_start == 156
    assert citation.span_end == 193
    assert "March 4, 2024 at 1:43 AM" in citation.quote
    
    # Check reasoning graph
    assert len(answer.reasoning_graph.nodes) == 2  # passage + event
    assert len(answer.reasoning_graph.edges) == 1  # passage -> event
    
    print("✓ Composer generates correct answer with citations and graph")


if __name__ == "__main__":
    test_stub_generates_correct_answers()
    test_composer_with_mock_retriever()
    print("\n✅ All simple tests passed!")