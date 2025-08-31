export interface TimelineEvent {
  id: number;
  label: string;
  time_start: string;
  time_end?: string | null;
  actors: string[];
  location?: string | null;
  confidence: number;
  source_type: string;
  provenance: Array<{
    document_id: number;
    page: number;
    span_start: number;
    span_end: number;
    quote: string;
  }>;
}

export interface TimelineResponse {
  items: TimelineEvent[];
  total: number;
  page: number;
  limit: number;
}

export interface TimelineFilters {
  page?: number;
  limit?: number;
  source_type?: string;
  actor?: string;
  date_from?: string;
  date_to?: string;
  confidence_min?: number;
  sort?: string;
}

export const timelineApi = {
  async fetchTimeline(filters: TimelineFilters = {}): Promise<TimelineResponse> {
    const params = new URLSearchParams();
    
    // Add non-empty filter parameters
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        params.append(key, String(value));
      }
    });

    const response = await fetch(`/api/v1/timeline?${params.toString()}`);
    
    if (!response.ok) {
      throw new Error(`Timeline fetch failed: ${response.status} ${response.statusText}`);
    }
    
    return response.json();
  }
};