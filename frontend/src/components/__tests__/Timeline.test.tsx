import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { Timeline } from '../Timeline';
import { timelineApi } from '../../api/timeline';
import type { TimelineResponse } from '../../api/timeline';

// Mock the timeline API
vi.mock('../../api/timeline', () => ({
  timelineApi: {
    fetchTimeline: vi.fn()
  }
}));

const mockTimelineApi = vi.mocked(timelineApi);

describe('Timeline Component', () => {
  const user = userEvent.setup();

  const mockTimelineResponse: TimelineResponse = {
    items: [
      {
        id: 1,
        label: 'Theft Incident',
        time_start: '2024-03-04T01:43:00',
        time_end: null,
        actors: ['John Smith', 'Officer Wilson'],
        location: '123 Main St',
        confidence: 0.95,
        source_type: 'STATE_DISCOVERY',
        provenance: [
          {
            document_id: 1,
            page: 1,
            span_start: 150,
            span_end: 195,
            quote: 'On March 4, 2024 at 1:43 AM, officers responded to a theft incident.'
          }
        ]
      },
      {
        id: 2,
        label: 'Charging Document Filed',
        time_start: '2024-03-09T00:00:00',
        time_end: null,
        actors: ['ASA Morgan'],
        location: null,
        confidence: 0.9,
        source_type: 'STATE_DISCOVERY',
        provenance: [
          {
            document_id: 2,
            page: 1,
            span_start: 40,
            span_end: 80,
            quote: 'Information filed on March 9, 2024'
          }
        ]
      },
      {
        id: 3,
        label: 'Letter Sent',
        time_start: '2024-04-02T00:00:00',
        time_end: null,
        actors: ['Attorney Chen'],
        location: null,
        confidence: 0.92,
        source_type: 'STATE_DISCOVERY',
        provenance: [
          {
            document_id: 3,
            page: 1,
            span_start: 60,
            span_end: 90,
            quote: 'sent on April 2, 2024'
          }
        ]
      }
    ],
    total: 3,
    page: 1,
    limit: 50
  };

  const filteredResponse: TimelineResponse = {
    items: [mockTimelineResponse.items[0]], // Only theft incident
    total: 1,
    page: 1,
    limit: 50
  };

  beforeEach(() => {
    vi.clearAllMocks();
    vi.useFakeTimers();
    
    // Mock window.open
    delete (global as any).open;
    (global as any).open = vi.fn();
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it('renders timeline with initial data load', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValue(mockTimelineResponse);
    render(<Timeline />);
    
    // Check loading state initially
    expect(screen.getByTestId('timeline-root')).toBeInTheDocument();
    
    // Wait for data to load
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
    
    // Check events are displayed
    expect(screen.getByTestId('timeline-row-0')).toBeInTheDocument();
    expect(screen.getByTestId('timeline-row-1')).toBeInTheDocument();
    expect(screen.getByTestId('timeline-row-2')).toBeInTheDocument();
    
    expect(mockTimelineApi.fetchTimeline).toHaveBeenCalledWith({});
  });

  it('handles source type filter changes', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(mockTimelineResponse);
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(filteredResponse);
    
    render(<Timeline />);
    
    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
    
    // Apply source type filter
    const sourceTypeButton = screen.getByTestId('filter-source_type');
    await user.click(sourceTypeButton);
    
    const stateDiscoveryOption = screen.getByRole('button', { name: /state_discovery/i });
    await user.click(stateDiscoveryOption);
    
    // Should trigger new API call
    await waitFor(() => {
      expect(mockTimelineApi.fetchTimeline).toHaveBeenCalledWith({
        source_type: 'STATE_DISCOVERY'
      });
    });
    
    // Check filtered results
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('1 of 1 events');
    });
  });

  it('handles date range filter', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(mockTimelineResponse);
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(filteredResponse);
    
    render(<Timeline />);
    
    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
    
    // Set date range
    const fromDateInput = screen.getByLabelText(/from date/i);
    const toDateInput = screen.getByLabelText(/to date/i);
    
    await user.type(fromDateInput, '2024-03-01');
    await user.type(toDateInput, '2024-03-05');
    
    // Apply filters
    const applyButton = screen.getByRole('button', { name: /apply filters/i });
    await user.click(applyButton);
    
    await waitFor(() => {
      expect(mockTimelineApi.fetchTimeline).toHaveBeenCalledWith({
        date_from: '2024-03-01',
        date_to: '2024-03-05'
      });
    });
  });

  it('handles confidence slider filter', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(mockTimelineResponse);
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(filteredResponse);
    
    render(<Timeline />);
    
    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
    
    // Set confidence filter
    const confidenceInput = screen.getByLabelText(/minimum confidence/i);
    await user.clear(confidenceInput);
    await user.type(confidenceInput, '0.9');
    
    // Apply filters
    const applyButton = screen.getByRole('button', { name: /apply filters/i });
    await user.click(applyButton);
    
    await waitFor(() => {
      expect(mockTimelineApi.fetchTimeline).toHaveBeenCalledWith({
        confidence_min: 0.9
      });
    });
  });

  it('handles actor search filter', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(mockTimelineResponse);
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(filteredResponse);
    
    render(<Timeline />);
    
    // Wait for initial load
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
    
    // Search for actor
    const actorInput = screen.getByLabelText(/actor search/i);
    await user.type(actorInput, 'John Smith');
    
    // Apply filters
    const applyButton = screen.getByRole('button', { name: /apply filters/i });
    await user.click(applyButton);
    
    await waitFor(() => {
      expect(mockTimelineApi.fetchTimeline).toHaveBeenCalledWith({
        actor: 'John Smith'
      });
    });
  });

  it('resets filters correctly', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(mockTimelineResponse);
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(filteredResponse);
    mockTimelineApi.fetchTimeline.mockResolvedValueOnce(mockTimelineResponse);
    
    render(<Timeline />);
    
    // Wait for initial load and apply some filters
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
    
    // Apply a filter
    const sourceTypeButton = screen.getByTestId('filter-source_type');
    await user.click(sourceTypeButton);
    const stateDiscoveryOption = screen.getByRole('button', { name: /state_discovery/i });
    await user.click(stateDiscoveryOption);
    
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('1 of 1 events');
    });
    
    // Reset filters
    const resetButton = screen.getByRole('button', { name: /reset filters/i });
    await user.click(resetButton);
    
    await waitFor(() => {
      expect(mockTimelineApi.fetchTimeline).toHaveBeenLastCalledWith({});
    });
    
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('3 of 3 events');
    });
  });

  it('handles timeline row clicks for document linking', async () => {
    mockTimelineApi.fetchTimeline.mockResolvedValue(mockTimelineResponse);
    render(<Timeline />);
    
    await waitFor(() => {
      expect(screen.getByTestId('timeline-row-0')).toBeInTheDocument();
    });
    
    // Click on first timeline row
    const firstRow = screen.getByTestId('timeline-row-0');
    await user.click(firstRow);
    
    // Should open document with highlighting
    expect(global.open).toHaveBeenCalledWith(
      '/documents/1?page=1&span_start=150&span_end=195',
      '_blank'
    );
  });

  it('displays virtualized list with correct total count', async () => {
    // Mock large dataset
    const largeDataset: TimelineResponse = {
      items: Array.from({ length: 20 }, (_, i) => ({
        ...mockTimelineResponse.items[0],
        id: i + 1,
        label: `Event ${i + 1}`
      })),
      total: 500,
      page: 1,
      limit: 20
    };
    
    mockTimelineApi.fetchTimeline.mockResolvedValue(largeDataset);
    render(<Timeline />);
    
    await waitFor(() => {
      expect(screen.getByTestId('timeline-count')).toHaveTextContent('500 of 500 events');
    });
    
    // Should show window of 20 items
    const rows = screen.getAllByTestId(/timeline-row-\d+/);
    expect(rows).toHaveLength(20);
  });

  it('handles API errors gracefully', async () => {
    const errorMessage = 'Timeline fetch failed';
    mockTimelineApi.fetchTimeline.mockRejectedValue(new Error(errorMessage));
    
    render(<Timeline />);
    
    await waitFor(() => {
      expect(screen.getByRole('alert')).toBeInTheDocument();
      expect(screen.getByText(/error loading timeline/i)).toBeInTheDocument();
    });
  });
});