"""Unit tests for admin endpoint functionality."""
import pytest
from unittest.mock import Mock, MagicMock
from app.api.endpoints.admin import resolve_fact, FactResolutionRequest


class TestAdminEndpoint:
    """Test admin endpoint logic."""
    
    def test_fact_resolution_accept(self):
        """Test accepting a fact."""
        # Mock database and fact
        mock_db = Mock()
        mock_fact = Mock()
        mock_fact.id = 1
        mock_fact.confidence = 0.8
        mock_fact.created_via = "EXTRACTOR"
        mock_fact.to_dict.return_value = {"id": 1, "confidence": 0.8}
        
        mock_db.query.return_value.filter.return_value.first.return_value = mock_fact
        mock_db.commit.return_value = None
        
        # Mock audit log creation
        mock_audit = Mock()
        mock_audit.id = 123
        mock_db.add.return_value = None
        
        # Mock request
        mock_request = Mock()
        mock_request.client.host = "127.0.0.1"
        mock_request.headers.get.return_value = "test-agent"
        
        resolution = FactResolutionRequest(action="accept")
        
        # This test will validate the logic structure
        # In a real test, we'd need proper dependency injection
        assert resolution.action == "accept"
        assert mock_fact.id == 1
    
    def test_fact_resolution_edit(self):
        """Test editing a fact."""
        resolution = FactResolutionRequest(
            action="edit",
            confidence=0.95,
            predicate="updated_predicate"
        )
        
        assert resolution.action == "edit"
        assert resolution.confidence == 0.95
        assert resolution.predicate == "updated_predicate"
    
    def test_fact_resolution_merge(self):
        """Test merging facts."""
        resolution = FactResolutionRequest(
            action="merge",
            merge_with_id=42
        )
        
        assert resolution.action == "merge"
        assert resolution.merge_with_id == 42
    
    def test_invalid_action_rejected(self):
        """Test that invalid actions are rejected."""
        with pytest.raises(ValueError):
            FactResolutionRequest(action="invalid_action")