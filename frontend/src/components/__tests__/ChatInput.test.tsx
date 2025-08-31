import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ChatInput } from '../ChatInput';

describe('ChatInput', () => {
  const mockOnSubmit = vi.fn();
  const user = userEvent.setup();

  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders with placeholder text', () => {
    render(<ChatInput onSubmit={mockOnSubmit} />);
    expect(screen.getByPlaceholderText('Ask a question about your documents...')).toBeInTheDocument();
  });

  it('renders with custom placeholder', () => {
    render(<ChatInput onSubmit={mockOnSubmit} placeholder="Custom placeholder" />);
    expect(screen.getByPlaceholderText('Custom placeholder')).toBeInTheDocument();
  });

  it('shows loading state when submitting', async () => {
    const slowSubmit = vi.fn(() => new Promise(resolve => setTimeout(resolve, 1000)));
    render(<ChatInput onSubmit={slowSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    const submitButton = screen.getByRole('button', { name: /submit query/i });
    
    await user.type(input, 'test query');
    await user.click(submitButton);
    
    expect(screen.getByRole('status', { name: /searching/i })).toBeInTheDocument();
    expect(screen.getByText('Searching...')).toBeInTheDocument();
    expect(submitButton).toBeDisabled();
  });

  it('debounces input after 400ms', async () => {
    render(<ChatInput onSubmit={mockOnSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    // Type multiple characters quickly
    await user.type(input, 'test');
    
    // Should not have called onSubmit yet
    expect(mockOnSubmit).not.toHaveBeenCalled();
    
    // Fast-forward time by 400ms
    vi.advanceTimersByTime(400);
    
    // Now it should have been called once with the final value
    await waitFor(() => {
      expect(mockOnSubmit).toHaveBeenCalledTimes(1);
      expect(mockOnSubmit).toHaveBeenCalledWith('test', expect.any(AbortController.prototype.constructor));
    });
  });

  it('cancels previous requests when typing new input', async () => {
    const abortSpy = vi.spyOn(AbortController.prototype, 'abort');
    render(<ChatInput onSubmit={mockOnSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    // Type first query
    await user.type(input, 'first');
    vi.advanceTimersByTime(200); // Partial debounce
    
    // Type more (should cancel previous)
    await user.type(input, ' query');
    vi.advanceTimersByTime(400);
    
    expect(abortSpy).toHaveBeenCalled();
  });

  it('handles form submission directly', async () => {
    render(<ChatInput onSubmit={mockOnSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    const form = input.closest('form');
    
    await user.type(input, 'direct submit');
    
    if (form) {
      fireEvent.submit(form);
    }
    
    await waitFor(() => {
      expect(mockOnSubmit).toHaveBeenCalledWith('direct submit', expect.any(AbortController.prototype.constructor));
    });
  });

  it('shows error state and retry button', async () => {
    const failingSubmit = vi.fn().mockRejectedValue(new Error('Network error'));
    render(<ChatInput onSubmit={failingSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'failing query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText('Network error')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /retry query/i })).toBeInTheDocument();
    });
  });

  it('retries on retry button click', async () => {
    const failingSubmit = vi.fn()
      .mockRejectedValueOnce(new Error('Network error'))
      .mockResolvedValueOnce(undefined);
    
    render(<ChatInput onSubmit={failingSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    // First attempt fails
    await user.type(input, 'retry test');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /retry query/i })).toBeInTheDocument();
    });
    
    // Click retry
    const retryButton = screen.getByRole('button', { name: /retry query/i });
    await user.click(retryButton);
    
    // Should retry with same query
    await waitFor(() => {
      expect(failingSubmit).toHaveBeenCalledTimes(2);
      expect(failingSubmit).toHaveBeenLastCalledWith('retry test', expect.any(AbortController.prototype.constructor));
    });
  });

  it('does not show error for aborted requests', async () => {
    const abortingSubmit = vi.fn().mockRejectedValue(new DOMException('Aborted', 'AbortError'));
    render(<ChatInput onSubmit={abortingSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    await user.type(input, 'aborted query');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(abortingSubmit).toHaveBeenCalled();
    });
    
    // Should not show error for aborted requests
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('clears error when user starts typing', async () => {
    const failingSubmit = vi.fn().mockRejectedValue(new Error('Network error'));
    render(<ChatInput onSubmit={failingSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    // Cause error
    await user.type(input, 'failing');
    vi.advanceTimersByTime(400);
    
    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
    
    // Start typing new query
    await user.clear(input);
    await user.type(input, 'new');
    
    // Error should be cleared
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('has proper accessibility attributes', () => {
    render(<ChatInput onSubmit={mockOnSubmit} />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    const submitButton = screen.getByRole('button', { name: /submit query/i });
    
    expect(input).toHaveAttribute('aria-label', 'Chat query input');
    expect(submitButton).toHaveAttribute('aria-label', 'Submit query');
  });

  it('is disabled when disabled prop is true', () => {
    render(<ChatInput onSubmit={mockOnSubmit} disabled />);
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    const submitButton = screen.getByRole('button', { name: /submit query/i });
    
    expect(input).toBeDisabled();
    expect(submitButton).toBeDisabled();
  });

  it('prevents submission of empty queries', async () => {
    render(<ChatInput onSubmit={mockOnSubmit} />);
    
    const submitButton = screen.getByRole('button', { name: /submit query/i });
    
    // Button should be disabled when no text
    expect(submitButton).toBeDisabled();
    
    const input = screen.getByRole('textbox', { name: /chat query input/i });
    
    // Type only whitespace
    await user.type(input, '   ');
    
    // Should still be disabled
    expect(submitButton).toBeDisabled();
    
    // Try to submit anyway
    vi.advanceTimersByTime(400);
    expect(mockOnSubmit).not.toHaveBeenCalled();
  });
});