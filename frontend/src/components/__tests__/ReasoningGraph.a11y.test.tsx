import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { axe, toHaveNoViolations } from 'jest-axe';
import { ReasoningGraph } from '../ReasoningGraph';
import type { ChatResponse } from '../../api/chat';

// Extend matchers for jest-axe
expect.extend(toHaveNoViolations);

describe('ReasoningGraph Accessibility', () => {
  const user = userEvent.setup();
  
  const mockGraph: ChatResponse['reasoning_graph'] = {
    nodes: [
      { id: 'p:101', type: 'passage', label: 'Police report excerpt' },
      { id: 'p:102', type: 'passage', label: 'Witness statement' },
      { id: 'f:201', type: 'fact', label: 'Time of incident' },
      { id: 'e:301', type: 'event', label: 'Theft occurred' }
    ],
    edges: [
      { from: 'p:101', to: 'f:201' },
      { from: 'f:201', to: 'e:301' },
      { from: 'p:102', to: 'e:301' }
    ]
  };

  const mockOnOpenCitation = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('ARIA and Accessibility', () => {
    it('should have no critical accessibility violations', async () => {
      const { container } = render(
        <ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />
      );
      
      const results = await axe(container);
      expect(results).toHaveNoViolations();
    });

    it('should have proper ARIA roles and labels', () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      // Graph container should have navigation role
      const graphContainer = screen.getByRole('navigation', { name: /reasoning graph/i });
      expect(graphContainer).toBeInTheDocument();
      
      // Each node should be a button with descriptive label
      const passageNode1 = screen.getByRole('button', { name: /passage: police report excerpt/i });
      expect(passageNode1).toBeInTheDocument();
      
      const factNode = screen.getByRole('button', { name: /fact: time of incident/i });
      expect(factNode).toBeInTheDocument();
      
      const eventNode = screen.getByRole('button', { name: /event: theft occurred/i });
      expect(eventNode).toBeInTheDocument();
    });

    it('should announce graph updates to screen readers', () => {
      const { rerender } = render(
        <ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />
      );
      
      const graphContainer = screen.getByRole('navigation', { name: /reasoning graph/i });
      expect(graphContainer).toHaveAttribute('aria-live', 'polite');
      
      // Update graph with new nodes
      const updatedGraph = {
        ...mockGraph,
        nodes: [...mockGraph.nodes, { id: 'f:202', type: 'fact', label: 'New fact' }]
      };
      
      rerender(<ReasoningGraph graph={updatedGraph} onOpenCitation={mockOnOpenCitation} />);
      
      // New node should be announced
      expect(screen.getByRole('button', { name: /fact: new fact/i })).toBeInTheDocument();
    });
  });

  describe('Focus Management', () => {
    it('should set focus on first node when graph appears', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      // First node should have tabindex="0"
      const firstNode = screen.getByRole('button', { name: /passage: police report excerpt/i });
      expect(firstNode).toHaveAttribute('tabindex', '0');
      
      // Other nodes should have tabindex="-1"
      const secondNode = screen.getByRole('button', { name: /passage: witness statement/i });
      expect(secondNode).toHaveAttribute('tabindex', '-1');
    });

    it('should show focus ring when node is focused', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const firstNode = screen.getByRole('button', { name: /passage: police report excerpt/i });
      
      // Focus the node
      firstNode.focus();
      
      // Check for focus styles (class or data attribute)
      expect(firstNode).toHaveClass('graph-node-focused');
    });
  });

  describe('Keyboard Navigation', () => {
    it('should navigate between nodes with arrow keys', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const node1 = screen.getByRole('button', { name: /passage: police report excerpt/i });
      const node2 = screen.getByRole('button', { name: /passage: witness statement/i });
      
      // Focus first node
      node1.focus();
      expect(node1).toBeFocused();
      
      // Press arrow right to move to next node in same layer
      await user.keyboard('{ArrowRight}');
      expect(node2).toBeFocused();
      expect(node2).toHaveAttribute('tabindex', '0');
      expect(node1).toHaveAttribute('tabindex', '-1');
      
      // Press arrow left to move back
      await user.keyboard('{ArrowLeft}');
      expect(node1).toBeFocused();
      expect(node1).toHaveAttribute('tabindex', '0');
      expect(node2).toHaveAttribute('tabindex', '-1');
    });

    it('should navigate between layers with up/down arrow keys', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const passageNode = screen.getByRole('button', { name: /passage: police report excerpt/i });
      const factNode = screen.getByRole('button', { name: /fact: time of incident/i });
      const eventNode = screen.getByRole('button', { name: /event: theft occurred/i });
      
      // Focus passage node
      passageNode.focus();
      expect(passageNode).toBeFocused();
      
      // Press arrow down to move to fact layer
      await user.keyboard('{ArrowDown}');
      expect(factNode).toBeFocused();
      
      // Press arrow down to move to event layer
      await user.keyboard('{ArrowDown}');
      expect(eventNode).toBeFocused();
      
      // Press arrow up to move back to fact layer
      await user.keyboard('{ArrowUp}');
      expect(factNode).toBeFocused();
    });

    it('should wrap around when reaching edge nodes', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const node1 = screen.getByRole('button', { name: /passage: police report excerpt/i });
      const node2 = screen.getByRole('button', { name: /passage: witness statement/i });
      
      // Focus last node in layer
      node2.focus();
      
      // Press arrow right should wrap to first node
      await user.keyboard('{ArrowRight}');
      expect(node1).toBeFocused();
      
      // Press arrow left should wrap to last node
      await user.keyboard('{ArrowLeft}');
      expect(node2).toBeFocused();
    });
  });

  describe('Interactive Actions', () => {
    it('should call onOpenCitation when Enter is pressed on passage node', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const passageNode = screen.getByRole('button', { name: /passage: police report excerpt/i });
      
      // Focus and activate with Enter
      passageNode.focus();
      await user.keyboard('{Enter}');
      
      expect(mockOnOpenCitation).toHaveBeenCalledWith({
        id: 'p:101',
        type: 'passage',
        label: 'Police report excerpt'
      });
    });

    it('should call onOpenCitation when Space is pressed on passage node', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const passageNode = screen.getByRole('button', { name: /passage: witness statement/i });
      
      // Focus and activate with Space
      passageNode.focus();
      await user.keyboard(' ');
      
      expect(mockOnOpenCitation).toHaveBeenCalledWith({
        id: 'p:102',
        type: 'passage',
        label: 'Witness statement'
      });
    });

    it('should not call onOpenCitation for non-passage nodes', async () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const factNode = screen.getByRole('button', { name: /fact: time of incident/i });
      const eventNode = screen.getByRole('button', { name: /event: theft occurred/i });
      
      // Try activating fact node
      factNode.focus();
      await user.keyboard('{Enter}');
      expect(mockOnOpenCitation).not.toHaveBeenCalled();
      
      // Try activating event node
      eventNode.focus();
      await user.keyboard(' ');
      expect(mockOnOpenCitation).not.toHaveBeenCalled();
    });
  });

  describe('Edge Relationships', () => {
    it('should describe node connections with aria-describedby', () => {
      render(<ReasoningGraph graph={mockGraph} onOpenCitation={mockOnOpenCitation} />);
      
      const passageNode = screen.getByRole('button', { name: /passage: police report excerpt/i });
      const factNode = screen.getByRole('button', { name: /fact: time of incident/i });
      
      // Nodes should have descriptions of their connections
      expect(passageNode).toHaveAttribute('aria-describedby');
      const description = passageNode.getAttribute('aria-describedby');
      
      if (description) {
        const descElement = document.getElementById(description);
        expect(descElement?.textContent).toMatch(/connects to.*time of incident/i);
      }
    });
  });

  describe('Empty Graph', () => {
    it('should handle empty graph gracefully', () => {
      const emptyGraph = { nodes: [], edges: [] };
      
      render(<ReasoningGraph graph={emptyGraph} onOpenCitation={mockOnOpenCitation} />);
      
      expect(screen.getByText(/no reasoning graph available/i)).toBeInTheDocument();
    });
  });
});