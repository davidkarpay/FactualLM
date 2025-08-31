"""Unit tests for reasoning graph structure validation."""
import pytest

from app.chat.composer import ReasoningGraph


class TestReasoningGraphShape:
    """Test reasoning graph validation rules."""
    
    def test_valid_graph_structure(self):
        """Test that valid graphs pass validation."""
        nodes = [
            {"id": "p:1", "type": "passage", "label": "Passage 1"},
            {"id": "f:1", "type": "fact", "label": "Fact 1"},
            {"id": "e:1", "type": "event", "label": "Event 1"}
        ]
        edges = [
            {"from": "p:1", "to": "f:1"},
            {"from": "f:1", "to": "e:1"}
        ]
        
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert graph.validate()
    
    def test_graph_requires_nodes_and_edges(self):
        """Test that graphs require both nodes and edges."""
        # Empty graph
        graph = ReasoningGraph(nodes=[], edges=[])
        assert not graph.validate()
        
        # Nodes without edges
        nodes = [{"id": "p:1", "type": "passage", "label": "Passage 1"}]
        graph = ReasoningGraph(nodes=nodes, edges=[])
        assert not graph.validate()
        
        # Edges without nodes
        edges = [{"from": "p:1", "to": "f:1"}]
        graph = ReasoningGraph(nodes=[], edges=edges)
        assert not graph.validate()
    
    def test_node_structure_validation(self):
        """Test that nodes have required fields."""
        # Valid node
        nodes = [{"id": "p:1", "type": "passage", "label": "Passage 1"}]
        edges = [{"from": "p:1", "to": "p:1"}]  # Self-loop for simplicity
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert graph.validate()
        
        # Missing id
        nodes = [{"type": "passage", "label": "Passage 1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
        
        # Missing type
        nodes = [{"id": "p:1", "label": "Passage 1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
        
        # Missing label
        nodes = [{"id": "p:1", "type": "passage"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
    
    def test_node_type_restrictions(self):
        """Test that node types are restricted to allowed values."""
        allowed_types = ["passage", "fact", "event"]
        
        for node_type in allowed_types:
            nodes = [{"id": "n:1", "type": node_type, "label": f"{node_type} node"}]
            edges = [{"from": "n:1", "to": "n:1"}]
            graph = ReasoningGraph(nodes=nodes, edges=edges)
            assert graph.validate()
        
        # Invalid type
        nodes = [{"id": "n:1", "type": "invalid", "label": "Invalid node"}]
        edges = [{"from": "n:1", "to": "n:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
    
    def test_edge_structure_validation(self):
        """Test that edges have required fields."""
        nodes = [
            {"id": "p:1", "type": "passage", "label": "Passage 1"},
            {"id": "f:1", "type": "fact", "label": "Fact 1"}
        ]
        
        # Valid edge
        edges = [{"from": "p:1", "to": "f:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert graph.validate()
        
        # Missing from
        edges = [{"to": "f:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
        
        # Missing to
        edges = [{"from": "p:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
    
    def test_edge_endpoints_must_exist(self):
        """Test that edge endpoints reference existing nodes."""
        nodes = [{"id": "p:1", "type": "passage", "label": "Passage 1"}]
        
        # Valid edge (self-reference)
        edges = [{"from": "p:1", "to": "p:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert graph.validate()
        
        # Invalid from reference
        edges = [{"from": "nonexistent", "to": "p:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
        
        # Invalid to reference
        edges = [{"from": "p:1", "to": "nonexistent"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert not graph.validate()
    
    def test_graph_forms_dag(self):
        """Test that graph forms a directed acyclic graph (no cycles)."""
        # Valid DAG
        nodes = [
            {"id": "p:1", "type": "passage", "label": "Passage 1"},
            {"id": "f:1", "type": "fact", "label": "Fact 1"},
            {"id": "e:1", "type": "event", "label": "Event 1"}
        ]
        edges = [
            {"from": "p:1", "to": "f:1"},
            {"from": "f:1", "to": "e:1"}
        ]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        assert graph.validate()
        assert graph.is_dag()
        
        # Cycle (should be invalid)
        edges_with_cycle = [
            {"from": "p:1", "to": "f:1"},
            {"from": "f:1", "to": "e:1"},
            {"from": "e:1", "to": "p:1"}  # Creates cycle
        ]
        graph = ReasoningGraph(nodes=nodes, edges=edges_with_cycle)
        assert not graph.is_dag()
    
    def test_graph_to_dict(self):
        """Test graph serialization."""
        nodes = [{"id": "p:1", "type": "passage", "label": "Passage 1"}]
        edges = [{"from": "p:1", "to": "p:1"}]
        graph = ReasoningGraph(nodes=nodes, edges=edges)
        
        expected = {
            "nodes": [{"id": "p:1", "type": "passage", "label": "Passage 1"}],
            "edges": [{"from": "p:1", "to": "p:1"}]
        }
        
        assert graph.to_dict() == expected