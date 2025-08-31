"""FactualLM FastAPI application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import documents, ingest, timeline, chat, admin
# from app.api.endpoints import extract  # Temporarily disabled due to spacy dependency
from app.core.config import settings
from app.db.database import init_db

# Create FastAPI app
app = FastAPI(
    title="FactualLM API",
    description="Fact-focused legal document discovery pipeline",
    version="0.1.0",
    debug=settings.DEBUG
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(ingest.router, prefix="/api/v1", tags=["ingestion"])
app.include_router(documents.router, prefix="/api/v1", tags=["documents"])
# app.include_router(extract.router, prefix="/api/v1/extract", tags=["extraction"])  # Temporarily disabled
app.include_router(timeline.router, prefix="/api/v1/timeline", tags=["timeline"])
app.include_router(chat.router, prefix="/api/v1/chat", tags=["chat"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["admin"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "FactualLM API",
        "version": "0.1.0",
        "status": "operational"
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    init_db()