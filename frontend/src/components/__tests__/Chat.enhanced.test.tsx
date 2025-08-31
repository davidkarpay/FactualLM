import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Chat } from '../Chat';
import { chatApi } from '../../api/chat';
import type { ChatResponse } from '../../api/chat';

// Mock the chat API
vi.mock('../../api/chat', () => ({
  chatApi: {
    chat: vi.fn()
  }
}));

// Mock ReasoningGraph component
vi.mock('../ReasoningGraph', () => ({
  ReasoningGraph: ({ graph }: { graph: any }) => (
    <div data-testid="reasoning-graph">
      Nodes: {graph.nodes.length}, Edges: {graph.edges.length}
    </div>
  )
}));

const mockChatApi = vi.mocked(chatApi);

describe('Chat Component - Enhanced Citation Features', () => {
  const user = userEvent.setup();
  
  const mockResponse: ChatResponse = {
    answer: 'The alleged offense occurred on March 4, 2024 at 1:43 AM.',
    citations: [
      {
        document_id: 'police_report.txt',
        page: 1,
        span_start: 156,
        span_end: 193,
        quote: 'On March 4, 2024 at 1:43 AM, officers responded to a theft incident.'
      }
    ],
    reasoning_graph: {
      nodes: [
        { id: 'p:101', type: 'passage', label: 'Incident report text' },
        { id: 'e:201', type: 'event', label: 'Theft Incident' }
      ],
      edges: [
        { from: 'p:101', to: 'e:201' }
      ]
    }
  };

  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    
    // Reset global.open mock
    delete (global as any).open;
    (global as any).open = vi.fn();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('displays testids for e2e testing', async () => {
    mockChatApi.chat.mockResolvedValue(mockResponse);
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'test query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      // Verify answer has testid
      expect(screen.getByTestId('chat-answer')).toBeInTheDocument();
      
      // Verify citation elements have testids
      expect(screen.getByTestId('citation-0')).toBeInTheDocument();
      expect(screen.getByTestId('citation-link-0')).toBeInTheDocument();
      expect(screen.getByTestId('citation-quote-0')).toBeInTheDocument();
    });
  });

  it('has enhanced accessibility for citations', async () => {
    mockChatApi.chat.mockResolvedValue(mockResponse);
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'test query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      const citationLink = screen.getByTestId('citation-link-0');
      
      // Should have descriptive aria-label
      expect(citationLink).toHaveAttribute('aria-label', 'Open police_report.txt page 1 in document viewer');
      
      // Should have preview indicator
      expect(citationLink).toHaveAttribute('data-has-preview', 'true');
      
      // Should have proper focus styles
      citationLink.focus();
      expect(citationLink).toBeFocused();
    });
  });

  it('citations are wrapped with preview functionality', async () => {
    mockChatApi.chat.mockResolvedValue(mockResponse);
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'test query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      const citationLink = screen.getByTestId('citation-link-0');
      
      // Should have CitationPreview wrapper attributes
      expect(citationLink).toHaveClass('citation-preview-trigger');
      expect(citationLink).toHaveAttribute('data-has-preview', 'true');
    });
  });
});