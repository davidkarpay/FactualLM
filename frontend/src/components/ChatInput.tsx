import React, { useState, useRef, useCallback } from 'react';
import { useDebounce } from '../hooks/useDebounce';

interface ChatInputProps {
  onSubmit: (query: string, signal?: AbortSignal) => Promise<void>;
  disabled?: boolean;
  placeholder?: string;
  className?: string;
}

export const ChatInput: React.FC<ChatInputProps> = ({
  onSubmit,
  disabled = false,
  placeholder = 'Ask a question about your documents...',
  className = ''
}) => {
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortControllerRef = useRef<AbortController | null>(null);

  const clearError = useCallback(() => {
    if (error) setError(null);
  }, [error]);

  const handleSubmit = useCallback(async (value: string) => {
    if (!value.trim()) return;
    
    // Cancel any existing request
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    // Create new abort controller
    abortControllerRef.current = new AbortController();
    
    setIsLoading(true);
    setError(null);
    
    try {
      await onSubmit(value.trim(), abortControllerRef.current.signal);
    } catch (err) {
      if (err instanceof Error && err.name !== 'AbortError') {
        setError(err.message);
      }
    } finally {
      setIsLoading(false);
    }
  }, [onSubmit]);

  const debouncedSubmit = useDebounce(handleSubmit, 400);

  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setQuery(value);
    clearError();
    
    // Cancel previous request when user types
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    
    // Debounced auto-submit
    if (value.trim()) {
      debouncedSubmit(value);
    }
  }, [debouncedSubmit, clearError]);

  const handleFormSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim() && !isLoading) {
      handleSubmit(query);
    }
  }, [query, isLoading, handleSubmit]);

  const handleRetry = useCallback(() => {
    if (query.trim()) {
      handleSubmit(query);
    }
  }, [query, handleSubmit]);

  return (
    <form onSubmit={handleFormSubmit} className={`chat-input-form ${className}`}>
      <div className="input-group">
        <div className="input-wrapper">
          <input
            type="text"
            value={query}
            onChange={handleInputChange}
            placeholder={placeholder}
            disabled={disabled || isLoading}
            className="chat-input"
            aria-label="Chat query input"
            aria-describedby={error ? 'chat-error' : undefined}
          />
          {isLoading && (
            <div 
              className="loading-spinner" 
              aria-label="Searching..."
              role="status"
            >
              <span className="spinner"></span>
            </div>
          )}
        </div>
        
        <button 
          type="submit" 
          disabled={disabled || isLoading || !query.trim()}
          className="chat-submit"
          aria-label={isLoading ? 'Searching...' : 'Submit query'}
        >
          {isLoading ? 'Searching...' : 'Ask'}
        </button>
      </div>
      
      {error && (
        <div 
          className="error-message" 
          role="alert"
          id="chat-error"
          aria-live="polite"
        >
          <p>{error}</p>
          <button 
            type="button"
            onClick={handleRetry}
            className="retry-button"
            aria-label="Retry query"
          >
            Retry
          </button>
        </div>
      )}

      <style jsx>{`
        .chat-input-form {
          width: 100%;
        }

        .input-group {
          display: flex;
          gap: 10px;
          align-items: stretch;
        }

        .input-wrapper {
          flex: 1;
          position: relative;
          display: flex;
          align-items: center;
        }

        .chat-input {
          width: 100%;
          padding: 12px 16px;
          padding-right: ${isLoading ? '50px' : '16px'};
          border: 2px solid #ddd;
          border-radius: 6px;
          font-size: 16px;
          transition: border-color 0.2s ease;
        }

        .chat-input:focus {
          outline: none;
          border-color: #007bff;
        }

        .chat-input:disabled {
          background-color: #f5f5f5;
          cursor: not-allowed;
        }

        .loading-spinner {
          position: absolute;
          right: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
        }

        .spinner {
          width: 20px;
          height: 20px;
          border: 2px solid #e3e3e3;
          border-top: 2px solid #007bff;
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }

        @keyframes spin {
          0% { transform: rotate(0deg); }
          100% { transform: rotate(360deg); }
        }

        .chat-submit {
          padding: 12px 24px;
          background: #007bff;
          color: white;
          border: none;
          border-radius: 6px;
          cursor: pointer;
          font-size: 16px;
          font-weight: 500;
          white-space: nowrap;
          transition: background-color 0.2s ease;
        }

        .chat-submit:hover:not(:disabled) {
          background: #0056b3;
        }

        .chat-submit:disabled {
          background: #ccc;
          cursor: not-allowed;
        }

        .error-message {
          margin-top: 12px;
          padding: 12px;
          background: #f8d7da;
          color: #721c24;
          border: 1px solid #f5c6cb;
          border-radius: 6px;
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 10px;
        }

        .error-message p {
          margin: 0;
          flex: 1;
        }

        .retry-button {
          padding: 6px 12px;
          background: #721c24;
          color: white;
          border: none;
          border-radius: 4px;
          cursor: pointer;
          font-size: 14px;
          white-space: nowrap;
        }

        .retry-button:hover {
          background: #5a1419;
        }
      `}</style>
    </form>
  );
};