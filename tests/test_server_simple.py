"""
Simple server test without full pipeline initialization.

This script starts a basic server for testing without requiring all components.
"""

import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Dict, Any, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Audio Customer Support Agent API - Test Mode",
    description="REST API for testing basic functionality",
    version="1.0.0-test"
)

# Simple request/response models
class TextRequest(BaseModel):
    text: str
    parameters: Optional[Dict[str, Any]] = {}

class HealthResponse(BaseModel):
    status: str
    components: Dict[str, bool]
    message: str

class TextResponse(BaseModel):
    response_text: str
    audio_available: bool
    processing_time_ms: int

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Audio Customer Support Agent API - Test Mode",
        "version": "1.0.0-test",
        "status": "Server is running",
        "docs": "/docs",
        "health": "/health"
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Basic health check."""
    return HealthResponse(
        status="healthy",
        components={
            "server": True,
            "stt_ready": False,
            "llm_ready": False,
            "tts_ready": False
        },
        message="Server running in test mode"
    )

@app.post("/chat/text", response_model=TextResponse)
async def chat_text(request: TextRequest):
    """Basic text processing endpoint."""
    import time
    start_time = time.time()
    
    # Simple test response
    response_text = f"Test response: I received your message '{request.text}'. This is a test response from the server without full pipeline integration."
    
    processing_time = int((time.time() - start_time) * 1000)
    
    return TextResponse(
        response_text=response_text,
        audio_available=False,
        processing_time_ms=processing_time
    )

@app.get("/test")
async def test_endpoint():
    """Test endpoint to verify server functionality."""
    return {
        "message": "Server is working correctly",
        "timestamp": asyncio.get_event_loop().time(),
        "endpoints": [
            "GET /",
            "GET /health", 
            "GET /test",
            "POST /chat/text",
            "GET /docs"
        ]
    }

if __name__ == "__main__":
    print("Starting test server on http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")