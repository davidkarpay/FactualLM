// Chat API client
export interface ChatRequest {
  query: string;
  k?: number;
}

export interface Citation {
  document_id: string;
  page: number;
  span_start: number;
  span_end: number;
  quote: string;
}

export interface ReasoningGraphNode {
  id: string;
  type: 'passage' | 'fact' | 'event';
  label: string;
}

export interface ReasoningGraphEdge {
  from: string;
  to: string;
}

export interface ReasoningGraph {
  nodes: ReasoningGraphNode[];
  edges: ReasoningGraphEdge[];
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  reasoning_graph: ReasoningGraph;
}

class ChatApi {
  private baseUrl: string;

  constructor(baseUrl: string = '/api/v1') {
    this.baseUrl = baseUrl;
  }

  async chat(request: ChatRequest, signal?: AbortSignal): Promise<ChatResponse> {
    const response = await fetch(`${this.baseUrl}/chat`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
      signal,
    });

    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Network error' }));
      throw new Error(error.detail || `HTTP ${response.status}: ${response.statusText}`);
    }

    return response.json();
  }
}

export const chatApi = new ChatApi();