import React, { useState, useEffect, useCallback, useMemo } from 'react';
import { TimelineFilters } from './TimelineFilters';
import { timelineApi } from '../api/timeline';
import type { TimelineEvent, TimelineFilters as TimelineFiltersType } from '../api/timeline';

interface TimelineState {
  events: TimelineEvent[];
  total: number;
  page: number;
  limit: number;
  loading: boolean;
  error: string | null;
}

// Simple virtualization hook
function useVirtual<T>(items: T[], windowSize = 20) {
  return useMemo(() => {
    const visibleItems = items.slice(0, windowSize);
    return {
      visibleItems,
      totalCount: items.length,
      isVirtualized: items.length > windowSize
    };
  }, [items, windowSize]);
}

export const Timeline: React.FC = () => {
  const [state, setState] = useState<TimelineState>({
    events: [],
    total: 0,
    page: 1,
    limit: 50,
    loading: false,
    error: null
  });

  const [filters, setFilters] = useState<TimelineFiltersType>({});

  // Virtualize the events list for performance
  const { visibleItems: visibleEvents, totalCount, isVirtualized } = useVirtual(state.events, 20);

  const fetchTimeline = useCallback(async (newFilters: TimelineFiltersType = {}) => {
    setState(prev => ({ ...prev, loading: true, error: null }));
    
    try {
      const response = await timelineApi.fetchTimeline({
        ...newFilters,
        limit: 100 // Load more items for virtualization
      });
      
      setState(prev => ({
        ...prev,
        events: response.items,
        total: response.total,
        page: response.page,
        limit: response.limit,
        loading: false
      }));
    } catch (error) {
      setState(prev => ({
        ...prev,
        loading: false,
        error: error instanceof Error ? error.message : 'Error loading timeline'
      }));
    }
  }, []);

  // Initial load
  useEffect(() => {
    fetchTimeline();
  }, [fetchTimeline]);

  const handleFiltersChange = useCallback((newFilters: TimelineFiltersType) => {
    setFilters(newFilters);
    fetchTimeline(newFilters);
  }, [fetchTimeline]);

  const handleResetFilters = useCallback(() => {
    setFilters({});
    fetchTimeline();
  }, [fetchTimeline]);

  const handleEventClick = useCallback((event: TimelineEvent) => {
    if (event.provenance && event.provenance.length > 0) {
      const provenance = event.provenance[0];
      const url = `/documents/${provenance.document_id}?page=${provenance.page}&span_start=${provenance.span_start}&span_end=${provenance.span_end}`;
      window.open(url, '_blank');
    }
  }, []);

  const formatDateTime = useCallback((dateTimeStr: string) => {
    try {
      const date = new Date(dateTimeStr);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
    } catch {
      return dateTimeStr;
    }
  }, []);

  return (
    <div data-testid="timeline-root" className="timeline-container">
      <div className="timeline-header">
        <h2>Timeline</h2>
        <p>Events extracted from your legal documents, ordered chronologically.</p>
      </div>

      <TimelineFilters 
        filters={filters}
        onFiltersChange={handleFiltersChange}
        onReset={handleResetFilters}
      />

      {state.error && (
        <div className="timeline-error" role="alert">
          <strong>Error loading timeline:</strong> {state.error}
        </div>
      )}

      <div className="timeline-status">
        {state.loading ? (
          <div className="loading-indicator" role="status" aria-label="Loading timeline">
            Loading timeline...
          </div>
        ) : (
          <div data-testid="timeline-count" className="timeline-count">
            {isVirtualized 
              ? `${visibleEvents.length} of ${state.total} events (showing first ${visibleEvents.length})`
              : `${state.total} of ${state.total} events`
            }
          </div>
        )}
      </div>

      {!state.loading && state.events.length === 0 && !state.error && (
        <div className="no-events">
          <p>No timeline events found. Try adjusting your filters or upload more documents.</p>
        </div>
      )}

      <div className="timeline-list">
        {visibleEvents.map((event, index) => (
          <div
            key={event.id}
            data-testid={`timeline-row-${index}`}
            className="timeline-row"
            onClick={() => handleEventClick(event)}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                handleEventClick(event);
              }
            }}
          >
            <div className="timeline-row-content">
              <div className="timeline-row-header">
                <h3 className="event-label">{event.label}</h3>
                <div className="event-metadata">
                  <span className="event-time">{formatDateTime(event.time_start)}</span>
                  <span className={`confidence-badge confidence-${Math.floor(event.confidence * 10)}`}>
                    {Math.round(event.confidence * 100)}%
                  </span>
                  <span className={`source-badge source-${event.source_type.toLowerCase()}`}>
                    {event.source_type.replace('_', ' ')}
                  </span>
                </div>
              </div>
              
              {event.actors.length > 0 && (
                <div className="event-actors">
                  <strong>Actors:</strong> {event.actors.join(', ')}
                </div>
              )}
              
              {event.location && (
                <div className="event-location">
                  <strong>Location:</strong> {event.location}
                </div>
              )}
              
              {event.provenance.length > 0 && (
                <div className="event-provenance">
                  <strong>Source:</strong> Document {event.provenance[0].document_id}, Page {event.provenance[0].page}
                </div>
              )}
            </div>
            
            <div className="click-indicator">→</div>
          </div>
        ))}
      </div>

      {isVirtualized && (
        <div className="virtualization-notice">
          <p>
            <strong>Note:</strong> Showing first {visibleEvents.length} of {state.total} events for performance. 
            Use filters to narrow results.
          </p>
        </div>
      )}

      <style jsx>{`
        .timeline-container {
          max-width: 1200px;
          margin: 0 auto;
          padding: 20px;
        }

        .timeline-header {
          margin-bottom: 30px;
        }

        .timeline-header h2 {
          color: #333;
          margin-bottom: 10px;
        }

        .timeline-header p {
          color: #666;
          font-size: 14px;
        }

        .timeline-error {
          background: #f8d7da;
          color: #721c24;
          padding: 15px;
          border-radius: 6px;
          margin-bottom: 20px;
          border: 1px solid #f5c6cb;
        }

        .timeline-status {
          margin-bottom: 20px;
          display: flex;
          align-items: center;
        }

        .loading-indicator {
          color: #666;
          font-style: italic;
        }

        .timeline-count {
          font-weight: bold;
          color: #333;
        }

        .no-events {
          text-align: center;
          padding: 40px;
          color: #666;
          background: #f8f9fa;
          border-radius: 8px;
        }

        .timeline-list {
          display: flex;
          flex-direction: column;
          gap: 15px;
        }

        .timeline-row {
          background: white;
          border: 1px solid #e0e0e0;
          border-radius: 8px;
          padding: 20px;
          cursor: pointer;
          transition: all 0.2s ease;
          display: flex;
          align-items: center;
          gap: 15px;
        }

        .timeline-row:hover {
          border-color: #007bff;
          box-shadow: 0 2px 8px rgba(0, 123, 255, 0.15);
        }

        .timeline-row:focus {
          outline: 2px solid #007bff;
          outline-offset: 2px;
        }

        .timeline-row-content {
          flex: 1;
        }

        .timeline-row-header {
          display: flex;
          justify-content: space-between;
          align-items: flex-start;
          margin-bottom: 10px;
        }

        .event-label {
          margin: 0;
          font-size: 18px;
          color: #333;
          flex: 1;
        }

        .event-metadata {
          display: flex;
          gap: 10px;
          align-items: center;
          flex-wrap: wrap;
        }

        .event-time {
          font-size: 14px;
          color: #666;
          white-space: nowrap;
        }

        .confidence-badge {
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 12px;
          font-weight: bold;
          white-space: nowrap;
        }

        .confidence-9, .confidence-10 {
          background: #d4edda;
          color: #155724;
        }

        .confidence-7, .confidence-8 {
          background: #fff3cd;
          color: #856404;
        }

        .confidence-0, .confidence-1, .confidence-2, .confidence-3, .confidence-4, .confidence-5, .confidence-6 {
          background: #f8d7da;
          color: #721c24;
        }

        .source-badge {
          padding: 2px 8px;
          border-radius: 12px;
          font-size: 12px;
          font-weight: bold;
          white-space: nowrap;
        }

        .source-state_discovery {
          background: #e3f2fd;
          color: #1976d2;
        }

        .source-investigation {
          background: #f3e5f5;
          color: #7b1fa2;
        }

        .source-defense_internal {
          background: #e8f5e8;
          color: #388e3c;
        }

        .event-actors,
        .event-location,
        .event-provenance {
          font-size: 14px;
          color: #666;
          margin-bottom: 5px;
        }

        .event-actors strong,
        .event-location strong,
        .event-provenance strong {
          color: #333;
        }

        .click-indicator {
          font-size: 24px;
          color: #007bff;
          opacity: 0.7;
        }

        .virtualization-notice {
          margin-top: 20px;
          padding: 15px;
          background: #e3f2fd;
          border-radius: 6px;
          text-align: center;
        }

        .virtualization-notice p {
          margin: 0;
          color: #1976d2;
          font-size: 14px;
        }
      `}</style>
    </div>
  );
};