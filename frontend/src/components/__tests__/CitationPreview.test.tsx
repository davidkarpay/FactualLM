import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CitationPreview } from '../CitationPreview';
import type { ChatResponse } from '../../api/chat';

// Mock timers for hover delays
vi.useFakeTimers();

describe('CitationPreview', () => {
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  
  const mockCitation: ChatResponse['citations'][0] = {
    document_id: 'test_document.pdf',
    page: 1,
    span_start: 100,
    span_end: 150,
    quote: 'This is a test citation quote from the document.'
  };

  beforeEach(() => {
    vi.clearAllTimers();
  });

  afterEach(() => {
    vi.runOnlyPendingTimers();
    vi.useRealTimers();
    vi.useFakeTimers();
  });

  it('renders children without preview initially', () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    expect(screen.getByRole('button', { name: 'Test Citation' })).toBeInTheDocument();
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });

  it('shows preview on hover after delay', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Hover over the button
    await user.hover(button);
    
    // Should not show immediately
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    
    // Advance past hover delay (300ms)
    vi.advanceTimersByTime(300);
    
    // Should now show the preview
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
    
    // Verify preview content
    expect(screen.getByText('test_document.pdf')).toBeInTheDocument();
    expect(screen.getByText('Page 1')).toBeInTheDocument();
    expect(screen.getByText('"This is a test citation quote from the document."')).toBeInTheDocument();
  });

  it('hides preview on mouse leave after delay', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Show preview first
    await user.hover(button);
    vi.advanceTimersByTime(300);
    
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
    
    // Move away from button
    await user.unhover(button);
    
    // Should still be visible initially
    expect(screen.getByRole('tooltip')).toBeInTheDocument();
    
    // Advance past hide delay (200ms)
    vi.advanceTimersByTime(200);
    
    // Should now be hidden
    await waitFor(() => {
      expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    });
  });

  it('shows preview on Enter key press', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    button.focus();
    
    // Press Enter
    await user.keyboard('{Enter}');
    
    // Advance past show delay
    vi.advanceTimersByTime(300);
    
    // Should show preview
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
  });

  it('shows preview on Space key press', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    button.focus();
    
    // Press Space
    await user.keyboard(' ');
    
    // Advance past show delay
    vi.advanceTimersByTime(300);
    
    // Should show preview
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
  });

  it('hides preview on Escape key press', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Show preview first
    button.focus();
    await user.keyboard('{Enter}');
    vi.advanceTimersByTime(300);
    
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
    
    // Press Escape
    await user.keyboard('{Escape}');
    
    // Advance past hide delay
    vi.advanceTimersByTime(200);
    
    // Should be hidden
    await waitFor(() => {
      expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
    });
  });

  it('applies correct attributes to trigger element', () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    expect(button).toHaveClass('citation-preview-trigger');
    expect(button).toHaveAttribute('data-has-preview', 'true');
  });

  it('prevents hiding when hovering over preview popup', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Show preview
    await user.hover(button);
    vi.advanceTimersByTime(300);
    
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
    
    const preview = screen.getByRole('tooltip');
    
    // Move from button to preview
    await user.unhover(button);
    fireEvent.mouseEnter(preview);
    
    // Advance past hide delay
    vi.advanceTimersByTime(200);
    
    // Should still be visible because we're hovering over the preview
    expect(screen.getByRole('tooltip')).toBeInTheDocument();
  });

  it('has correct accessibility attributes on preview', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Show preview
    await user.hover(button);
    vi.advanceTimersByTime(300);
    
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
    
    const preview = screen.getByRole('tooltip');
    expect(preview).toHaveAttribute('aria-label', 'Citation preview for test_document.pdf');
  });

  it('cancels show timer when hiding', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Start hover
    await user.hover(button);
    
    // Immediately move away before show delay
    await user.unhover(button);
    
    // Advance past both timers
    vi.advanceTimersByTime(500);
    
    // Should never have shown
    expect(screen.queryByRole('tooltip')).not.toBeInTheDocument();
  });

  it('cancels hide timer when hovering again', async () => {
    render(
      <CitationPreview citation={mockCitation}>
        <button>Test Citation</button>
      </CitationPreview>
    );

    const button = screen.getByRole('button', { name: 'Test Citation' });
    
    // Show preview
    await user.hover(button);
    vi.advanceTimersByTime(300);
    
    await waitFor(() => {
      expect(screen.getByRole('tooltip')).toBeInTheDocument();
    });
    
    // Start hiding
    await user.unhover(button);
    
    // Hover again before hide delay completes
    await user.hover(button);
    
    // Advance past original hide delay
    vi.advanceTimersByTime(200);
    
    // Should still be visible
    expect(screen.getByRole('tooltip')).toBeInTheDocument();
  });
});