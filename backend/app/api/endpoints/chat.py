"""Chat API endpoints."""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from typing import Any, Dict, List

from app.db.database import get_db
from app.chat.composer import ChatComposer
from app.chat.retrieval import ChatRetriever
from app.llm.stub_adapter import StubAdapter
from app.core.config import settings

router = APIRouter()


class ChatRequest(BaseModel):
    """Chat request model."""
    query: str = Field(..., min_length=1, max_length=1000, description="User query")
    k: int = Field(4, ge=1, le=10, description="Minimum citations required")


class CitationResponse(BaseModel):
    """Citation response model."""
    document_id: str
    page: int
    span_start: int
    span_end: int
    quote: str


class ReasoningGraphNode(BaseModel):
    """Reasoning graph node."""
    id: str
    type: str
    label: str


class ReasoningGraphEdge(BaseModel):
    """Reasoning graph edge."""
    from_: str = Field(..., alias="from")
    to: str


class ReasoningGraphResponse(BaseModel):
    """Reasoning graph response model."""
    nodes: List[ReasoningGraphNode]
    edges: List[ReasoningGraphEdge]


class ChatResponse(BaseModel):
    """Chat response model."""
    answer: str
    citations: List[CitationResponse]
    reasoning_graph: ReasoningGraphResponse


@router.post("", response_model=ChatResponse, tags=["chat"])
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Answer questions based on ingested documents with citations and reasoning graph.
    
    This endpoint:
    1. Retrieves relevant passages, facts, and events
    2. Evaluates evidence against threshold (k citations minimum)  
    3. Generates grounded answer with full provenance
    4. Returns structured response with citations and reasoning graph
    
    **Refusal Policy**: 
    - Refuses to answer if fewer than k supporting citations found
    - Only answers based on available document evidence
    - No speculative or general knowledge responses
    
    **Citation Format**:
    - document_id: Filename of source document
    - page: Page number (≥1) 
    - span_start/span_end: Character offsets in source text
    - quote: Extracted text (≤300 characters)
    
    **Reasoning Graph**:
    - nodes: passage/fact/event nodes with IDs and labels
    - edges: directed relationships between nodes
    - Forms DAG showing evidence flow: passage → fact → event
    """
    try:
        # Initialize components
        retriever = ChatRetriever(db=db)
        llm_adapter = StubAdapter()  # Use deterministic stub for now
        composer = ChatComposer(retriever=retriever, llm_adapter=llm_adapter)
        
        # Compose answer
        answer = composer.compose(request.query, k=request.k)
        
        # Convert to response format
        citations = [
            CitationResponse(
                document_id=c.document_id,
                page=c.page,
                span_start=c.span_start,
                span_end=c.span_end,
                quote=c.quote
            )
            for c in answer.citations
        ]
        
        nodes = [
            ReasoningGraphNode(
                id=node["id"],
                type=node["type"],
                label=node["label"]
            )
            for node in answer.reasoning_graph.nodes
        ]
        
        edges = [
            ReasoningGraphEdge(
                from_=edge["from"],
                to=edge["to"]
            )
            for edge in answer.reasoning_graph.edges
        ]
        
        reasoning_graph = ReasoningGraphResponse(
            nodes=nodes,
            edges=edges
        )
        
        return ChatResponse(
            answer=answer.answer,
            citations=citations,
            reasoning_graph=reasoning_graph
        )
        
    except Exception as e:
        # Log error for debugging  
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"Error: {str(e)}"  # Temporarily expose error for debugging
        )