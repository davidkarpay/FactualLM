import { describe, it, expect, vi, beforeEach } from 'vitest';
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

describe('Chat Component', () => {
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

  it('renders chat header and input', () => {
    render(<Chat />);
    
    expect(screen.getByText('FactualLM Chat')).toBeInTheDocument();
    expect(screen.getByText(/Ask questions about your legal documents/)).toBeInTheDocument();
    expect(screen.getByPlaceholderText('Ask a question about your documents...')).toBeInTheDocument();
  });

  it('handles successful chat submission', async () => {
    mockChatApi.chat.mockResolvedValue(mockResponse);
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    // Type query and wait for debounce
    await user.type(input, 'When did the alleged offense occur?');
    vi.advanceTimersByTime(400);
    
    // Wait for API call and response
    await waitFor(() => {
      expect(mockChatApi.chat).toHaveBeenCalledWith(
        { query: 'When did the alleged offense occur?', k: 4 },
        expect.any(AbortController.prototype.constructor)
      );
    });
    
    // Check response is displayed
    await waitFor(() => {
      expect(screen.getByText('Answer')).toBeInTheDocument();
      expect(screen.getByText('The alleged offense occurred on March 4, 2024 at 1:43 AM.')).toBeInTheDocument();
    });
  });

  it('displays citations with clickable links', async () => {
    mockChatApi.chat.mockResolvedValue(mockResponse);
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'test query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(screen.getByText('Citations')).toBeInTheDocument();
    });
    
    // Check citation display with new testids and aria-label
    const citationLink = screen.getByTestId('citation-link-0');
    expect(citationLink).toHaveTextContent('police_report.txt (Page 1)');
    expect(citationLink).toHaveAttribute('aria-label', 'Open police_report.txt page 1 in document viewer');
    expect(screen.getByText(/On March 4, 2024 at 1:43 AM/)).toBeInTheDocument();
    
    // Test citation click
    await user.click(citationLink);
    
    expect(global.open).toHaveBeenCalledWith(
      '/documents/police_report.txt?page=1&span_start=156&span_end=193',
      '_blank'
    );
  });

  it('displays reasoning graph when available', async () => {
    mockChatApi.chat.mockResolvedValue(mockResponse);
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'test query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(screen.getByText('Reasoning Graph')).toBeInTheDocument();
      expect(screen.getByTestId('reasoning-graph')).toBeInTheDocument();
      expect(screen.getByText('Nodes: 2, Edges: 1')).toBeInTheDocument();
    });
  });

  it('handles API errors gracefully', async () => {
    const errorMessage = 'Network error occurred';
    mockChatApi.chat.mockRejectedValue(new Error(errorMessage));
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'failing query');
    vi.advanceTimersByTime(400);
    
    // Wait for error to appear in ChatInput component
    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(errorMessage)).toBeInTheDocument();
    });
  });

  it('handles aborted requests without showing error', async () => {
    mockChatApi.chat.mockRejectedValue(new DOMException('Aborted', 'AbortError'));
    render(<Chat />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'aborted query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(mockChatApi.chat).toHaveBeenCalled();
    });
    
    // Should not show error for aborted requests
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('handles empty response gracefully', async () => {
    const emptyResponse: ChatResponse = {\n      answer: 'I cannot answer that question based on the available evidence.',\n      citations: [],\n      reasoning_graph: { nodes: [], edges: [] }\n    };\n    \n    mockChatApi.chat.mockResolvedValue(emptyResponse);\n    render(<Chat />);\n    \n    const input = screen.getByRole('textbox', { name: /chat query input/i });\n    \n    await user.type(input, 'unanswerable query');\n    vi.advanceTimersByTime(400);\n    \n    await waitFor(() => {\n      expect(screen.getByText('I cannot answer that question based on the available evidence.')).toBeInTheDocument();\n    });\n    \n    // Should not show citations or reasoning graph sections\n    expect(screen.queryByText('Citations')).not.toBeInTheDocument();\n    expect(screen.queryByText('Reasoning Graph')).not.toBeInTheDocument();\n  });\n\n  it('cancels previous requests when new input is typed', async () => {\n    const abortSpy = vi.spyOn(AbortController.prototype, 'abort');\n    mockChatApi.chat.mockImplementation(() => new Promise(resolve => \n      setTimeout(() => resolve(mockResponse), 1000)\n    ));\n    \n    render(<Chat />);\n    \n    const input = screen.getByRole('textbox', { name: /chat query input/i });\n    \n    // Type first query\n    await user.type(input, 'first query');\n    vi.advanceTimersByTime(400);\n    \n    // Type new query before first completes\n    await user.clear(input);\n    await user.type(input, 'second query');\n    \n    // Should have cancelled the first request\n    expect(abortSpy).toHaveBeenCalled();\n  });\n\n  it('prevents multiple simultaneous requests', async () => {\n    let resolvePromise: (value: ChatResponse) => void;\n    const slowPromise = new Promise<ChatResponse>((resolve) => {\n      resolvePromise = resolve;\n    });\n    \n    mockChatApi.chat.mockReturnValue(slowPromise);\n    render(<Chat />);\n    \n    const input = screen.getByRole('textbox', { name: /chat query input/i });\n    \n    // Start first request\n    await user.type(input, 'slow query');\n    vi.advanceTimersByTime(400);\n    \n    // Try to start second request immediately\n    const submitButton = screen.getByRole('button', { name: /submit query/i });\n    await user.click(submitButton);\n    \n    // Should only have been called once\n    expect(mockChatApi.chat).toHaveBeenCalledTimes(1);\n    \n    // Resolve the promise to clean up\n    resolvePromise!(mockResponse);\n  });\n});