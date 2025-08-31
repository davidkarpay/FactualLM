"""Unit tests for chat answer selection and composition."""
import pytest
from unittest.mock import Mock, MagicMock

from app.chat.composer import ChatComposer, ChatAnswer, Citation, ReasoningGraph


class TestChatAnswerSelection:
    """Test answer selection logic."""
    
    def test_refuses_when_evidence_below_threshold(self):
        """Test that composer refuses when evidence < threshold."""
        composer = ChatComposer()
        composer.retriever = Mock()
        composer.retriever.retrieve_passages.return_value = []  # No evidence
        
        answer = composer.compose("What is the charge?", k=4)
        
        assert "cannot answer" in answer.answer.lower()
        assert len(answer.citations) == 0
        assert len(answer.reasoning_graph.nodes) == 0
    
    def test_returns_citations_when_evidence_above_threshold(self):
        """Test that composer returns citations when evidence >= threshold."""
        composer = ChatComposer()
        composer.retriever = Mock()
        
        # Mock retrieval results
        mock_passages = [
            {
                "id": 1,
                "document_id": 1,
                "text": "The defendant was charged with theft.",
                "page": 1,
                "span_start": 0,
                "span_end": 38
            }
        ]
        composer.retriever.retrieve_passages.return_value = mock_passages
        composer.retriever.get_document_by_id.return_value = Mock(filename="test.pdf")
        
        answer = composer.compose("What is the charge?", k=1)
        
        assert "theft" in answer.answer.lower()
        assert len(answer.citations) >= 1
        assert len(answer.reasoning_graph.nodes) >= 1
    
    def test_composer_builds_reasoning_graph(self):
        """Test that composer builds valid reasoning graph."""
        composer = ChatComposer()
        composer.retriever = Mock()
        
        # Mock complex retrieval with passage -> fact -> event chain
        mock_passages = [{"id": 1, "text": "Text", "document_id": 1, "page": 1, "span_start": 0, "span_end": 4}]
        mock_facts = [{"id": 2, "predicate": "charged_with", "subject_entity_id": 1}]
        mock_events = [{"id": 3, "label": "Charging Event", "derived_fact_ids": [2]}]
        
        composer.retriever.retrieve_passages.return_value = mock_passages
        composer.retriever.get_facts_for_passages.return_value = mock_facts
        composer.retriever.get_events_for_facts.return_value = mock_events
        composer.retriever.get_document_by_id.return_value = Mock(filename="test.pdf")
        
        answer = composer.compose("When was the charge filed?", k=1)
        
        # Verify graph structure
        graph = answer.reasoning_graph
        assert len(graph.nodes) >= 2  # At least passage and fact/event
        assert len(graph.edges) >= 1  # At least one connection
        
        # Verify node types
        node_types = {n["type"] for n in graph.nodes}
        assert node_types.issubset({"passage", "fact", "event"})
    
    def test_evidence_threshold_configurable(self):
        """Test that evidence threshold k is respected."""
        composer = ChatComposer()
        composer.retriever = Mock()
        
        # Return 2 passages when k=4 is requested
        mock_passages = [
            {"id": 1, "text": "Text1", "document_id": 1, "page": 1, "span_start": 0, "span_end": 5},
            {"id": 2, "text": "Text2", "document_id": 1, "page": 1, "span_start": 10, "span_end": 15}
        ]
        composer.retriever.retrieve_passages.return_value = mock_passages
        composer.retriever.get_document_by_id.return_value = Mock(filename="test.pdf")
        
        # Should refuse with k=4 but only 2 passages
        answer = composer.compose("What happened?", k=4)
        assert "cannot answer" in answer.answer.lower()
        
        # Should accept with k=2 and 2 passages
        answer = composer.compose("What happened?", k=2)
        assert "cannot answer" not in answer.answer.lower()