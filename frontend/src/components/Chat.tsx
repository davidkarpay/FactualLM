import React, { useState, useCallback } from 'react';
import { chatApi, ChatRequest, ChatResponse } from '../api/chat';
import { ReasoningGraph } from './ReasoningGraph';
import { ChatInput } from './ChatInput';
import { CitationPreview } from './CitationPreview';

interface ChatState {
  response: ChatResponse | null;
  loading: boolean;
  error: string | null;
}

export const Chat: React.FC = () => {
  const [state, setState] = useState<ChatState>({
    response: null,
    loading: false,
    error: null
  });

  const handleSubmit = useCallback(async (query: string, signal?: AbortSignal) => {
    if (!query.trim()) {
      return;
    }

    setState(prev => ({ ...prev, loading: true, error: null }));

    try {
      const request: ChatRequest = {
        query: query.trim(),
        k: 4
      };
      
      const response = await chatApi.chat(request, signal);
      setState(prev => ({ 
        ...prev, 
        response,
        loading: false 
      }));
    } catch (error) {
      if (error instanceof Error && error.name === 'AbortError') {
        // Request was cancelled, don't show error
        setState(prev => ({ ...prev, loading: false }));
        return;
      }
      
      setState(prev => ({ 
        ...prev, 
        error: error instanceof Error ? error.message : 'An error occurred',
        loading: false 
      }));
    }
  }, []);


  const handleCitationClick = (citation: ChatResponse['citations'][0]) => {
    // Route to document viewer with highlighting
    const url = `/documents/${citation.document_id}?page=${citation.page}&span_start=${citation.span_start}&span_end=${citation.span_end}`;
    window.open(url, '_blank');
  };

  const handleGraphNodeClick = (node: any) => {
    // For passage nodes, try to find corresponding citation and open it
    if (node.type === 'passage') {
      // Extract document info from node id (e.g., "p:101" might map to first citation)
      // In a real implementation, you'd have better mapping between nodes and citations
      const citationIndex = 0; // Default to first citation
      if (state.response && state.response.citations[citationIndex]) {
        handleCitationClick(state.response.citations[citationIndex]);
      }
    }
  };

  return (
    <div className="chat-container">
      <div className="chat-header">
        <h2>FactualLM Chat</h2>
        <p>Ask questions about your legal documents. Answers are grounded in uploaded evidence.</p>
      </div>

      <div className="chat-form">
        <ChatInput 
          onSubmit={handleSubmit}
          disabled={state.loading}
          placeholder="Ask a question about your documents..."
        />
      </div>


      {state.response && (
        <div className="chat-response">
          <div className="answer-section">
            <h3>Answer</h3>
            <p className="answer-text" data-testid="chat-answer">{state.response.answer}</p>
          </div>

          {state.response.citations.length > 0 && (
            <div className="citations-section">
              <h3>Citations</h3>
              <div className="citations-list">
                {state.response.citations.map((citation, index) => (
                  <div key={index} className="citation-item" data-testid={`citation-${index}`}>
                    <div className="citation-header">
                      <span className="citation-number">{index + 1}</span>
                      <CitationPreview citation={citation}>
                        <button 
                          className="citation-link"
                          onClick={() => handleCitationClick(citation)}
                          aria-label={`Open ${citation.document_id} page ${citation.page} in document viewer`}
                          title="Open in document viewer"
                          data-testid={`citation-link-${index}`}
                        >
                          {citation.document_id} (Page {citation.page})
                        </button>
                      </CitationPreview>
                    </div>
                    <blockquote className="citation-quote" data-testid={`citation-quote-${index}`}>
                      "{citation.quote}"
                    </blockquote>
                  </div>
                ))}
              </div>
            </div>
          )}

          {state.response.reasoning_graph.nodes.length > 0 && (
            <div className="reasoning-section">
              <h3>Reasoning Graph</h3>
              <ReasoningGraph 
                graph={state.response.reasoning_graph} 
                onOpenCitation={handleGraphNodeClick}
              />
            </div>
          )}
        </div>
      )}

      <style jsx>{`
        .chat-container {
          max-width: 800px;
          margin: 0 auto;
          padding: 20px;
        }

        .chat-header {
          margin-bottom: 30px;
        }

        .chat-header h2 {
          color: #333;
          margin-bottom: 10px;
        }

        .chat-header p {
          color: #666;
          font-size: 14px;
        }

        .chat-form {
          margin-bottom: 30px;
        }

        .input-group {
          display: flex;
          gap: 10px;
        }

        .chat-input {
          flex: 1;
          padding: 12px 16px;
          border: 2px solid #ddd;
          border-radius: 6px;
          font-size: 16px;
        }

        .chat-input:focus {
          outline: none;
          border-color: #007bff;
        }

        .chat-submit {
          padding: 12px 24px;
          background: #007bff;
          color: white;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          font-size: 16px;
        }

        .chat-submit:disabled {
          background: #ccc;
          cursor: not-allowed;
        }

        .chat-error {
          background: #f8d7da;
          color: #721c24;
          padding: 12px;
          border-radius: 6px;
          margin-bottom: 20px;
        }

        .chat-response {
          border: 1px solid #e0e0e0;
          border-radius: 8px;
          overflow: hidden;
        }

        .answer-section,
        .citations-section,
        .reasoning-section {
          padding: 20px;
          border-bottom: 1px solid #e0e0e0;
        }

        .reasoning-section {
          border-bottom: none;
        }

        .answer-section h3,
        .citations-section h3,
        .reasoning-section h3 {
          margin: 0 0 15px 0;
          color: #333;
          font-size: 18px;
        }

        .answer-text {
          font-size: 16px;
          line-height: 1.6;
          margin: 0;
        }

        .citations-list {
          display: flex;
          flex-direction: column;
          gap: 15px;
        }

        .citation-item {
          border: 1px solid #e0e0e0;
          border-radius: 6px;
          padding: 15px;
        }

        .citation-header {
          display: flex;
          align-items: center;
          gap: 10px;
          margin-bottom: 10px;
        }

        .citation-number {
          background: #007bff;
          color: white;
          width: 24px;
          height: 24px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 12px;
          font-weight: bold;
        }

        .citation-link {
          background: none;
          border: none;
          color: #007bff;
          cursor: pointer;
          text-decoration: underline;
          font-size: 14px;
          transition: color 0.2s ease;
          border-radius: 3px;
          padding: 2px 4px;
          margin: -2px -4px;
        }

        .citation-link:hover {
          color: #0056b3;
          background: rgba(0, 123, 255, 0.1);
        }

        .citation-link:focus {
          outline: 2px solid #007bff;
          outline-offset: 2px;
        }

        .citation-quote {
          margin: 0;
          padding: 10px;
          background: #f8f9fa;
          border-left: 4px solid #007bff;
          font-style: italic;
          font-size: 14px;
        }
      `}</style>
    </div>
  );
};