"""
FastAPI Server for Audio Customer Support Agent

This module provides REST API endpoints for testing the audio support pipeline.
Students can use this server to test their implementations via HTTP requests.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import Response, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, Optional
import asyncio
import logging
import os
from contextlib import asynccontextmanager

from src.pipeline import AudioSupportPipeline


# Global pipeline instance
pipeline: Optional[AudioSupportPipeline] = None

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan event handler for FastAPI startup and shutdown.
    """
    global pipeline
    
    # Startup
    try:
        logger.info("Starting Audio Support Agent API server...")
        
        # Configuration for our implemented components
        pipeline_config = {
            "stt": {
                "model_size": "base",  # OpenAI Whisper model
                "device": "cpu",
                "language": "en"
            },
            "llm": {
                "model_name": "gpt-3.5-turbo",
                "temperature": 0.7,
                "max_tokens": 150
            },
            "tts": {
                "backend": "edge_tts",  # Free TTS service
                "voice": "en-US-AriaNeural",
                "rate": "+0%",
                "volume": "+0%"
            },
            "logging": {
                "level": "INFO"
            }
        }
        
        # Create and initialize pipeline with our implemented components
        logger.info("Initializing pipeline with implemented components...")
        pipeline = AudioSupportPipeline(config=pipeline_config)
        
        # Initialize all components
        initialization_success = await pipeline.initialize()
        
        if initialization_success:
            logger.info("✅ Pipeline initialized successfully!")
            health_status = await pipeline.health_check()
            logger.info(f"Pipeline health: {health_status['status']}")
            logger.info(f"Components: {health_status['message']}")
        else:
            logger.warning("⚠️ Pipeline initialization incomplete (LLM agent not ready)")
            logger.info("Server will still start with limited functionality")
            # Keep pipeline instance for partial functionality
            
    except Exception as e:
        logger.error(f"Failed to initialize pipeline: {str(e)}")
        import traceback
        traceback.print_exc()
        logger.info("Server starting without pipeline (debug mode)")
        pipeline = None
    
    yield  # Server is running
    
    # Shutdown
    if pipeline:
        logger.info("Shutting down pipeline...")
        await pipeline.cleanup()
        pipeline = None


class TextRequest(BaseModel):
    """Request model for text-based queries."""
    text: str
    parameters: Optional[Dict[str, Any]] = {}


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
    components: Dict[str, bool]
    message: str


class TextResponse(BaseModel):
    """Response model for text queries."""
    response_text: str
    audio_available: bool
    processing_time_ms: int


app = FastAPI(
    title="Audio Customer Support Agent API",
    description="REST API for testing the STT -> LLM -> TTS pipeline",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_model=Dict[str, str])
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Audio Customer Support Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns the status of all pipeline components.
    """
    global pipeline
    
    if not pipeline:
        return HealthResponse(
            status="unhealthy",
            components={
                "pipeline_initialized": False,
                "stt_ready": False,
                "llm_ready": False,
                "tts_ready": False
            },
            message="Pipeline not initialized"
        )
    
    try:
        # Get health status from our implemented pipeline
        health_status = await pipeline.health_check()
        
        # Convert to expected format
        components = {
            "pipeline_initialized": health_status["pipeline_initialized"],
            "stt_ready": health_status["components"].get("stt", {}).get("status") == "healthy",
            "llm_ready": health_status["components"].get("llm", {}).get("status") == "healthy",
            "tts_ready": health_status["components"].get("tts", {}).get("status") == "healthy"
        }
        
        return HealthResponse(
            status=health_status["status"],
            components=components,
            message=health_status["message"]
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthResponse(
            status="error",
            components={},
            message=f"Health check failed: {str(e)}"
        )


@app.post("/chat/text", response_model=TextResponse)
async def chat_text(request: TextRequest):
    """
    Process text query through the LLM agent.
    
    This endpoint allows testing the LLM component without audio processing.
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    try:
        import time
        start_time = time.time()
        
        # Process text through the LLM agent directly
        if pipeline.llm_agent and hasattr(pipeline.llm_agent, 'process_query'):
            response_text = await pipeline.llm_agent.process_query(request.text)
        else:
            # Fallback response if LLM agent not fully ready
            response_text = f"Thank you for your message: '{request.text}'. I'm here to help with customer support. However, the LLM agent is still being initialized. Please try again in a moment."
        
        processing_time = int((time.time() - start_time) * 1000)
        
        return TextResponse(
            response_text=response_text,
            audio_available=pipeline.tts is not None,
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"Text processing failed: {str(e)}")
        # Return a helpful error response instead of raising
        return TextResponse(
            response_text="I apologize, but I'm experiencing technical difficulties right now. Please try again later or contact our support team for immediate assistance.",
            audio_available=False,
            processing_time_ms=0
        )


@app.post("/chat/audio")
async def chat_audio(audio: UploadFile = File(...)):
    """
    TODO: Process audio query through the complete pipeline.
    
    This endpoint handles the full STT -> LLM -> TTS pipeline.
    
    Args:
        audio: Audio file upload (WAV, MP3, etc.)
        
    Returns:
        Audio response as bytes
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    try:
        # TODO: Read audio file
        audio_bytes = await audio.read()
        
        # TODO: Validate audio format/size
        if len(audio_bytes) == 0:
            raise HTTPException(status_code=400, detail="Empty audio file")
        
        # TODO: Process through pipeline
        # response_audio = await pipeline.process_audio(audio_bytes)
        response_audio = b"TODO: Implement audio processing"
        
        # TODO: Return audio response
        return Response(
            content=response_audio,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": "attachment; filename=response.mp3"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Audio processing failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/chat/audio/{text}")
async def text_to_audio(text: str):
    """
    TODO: Convert text to audio using TTS.
    
    Useful for testing TTS component independently.
    
    Args:
        text: Text to convert to speech
        
    Returns:
        Audio file as bytes
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    try:
        # TODO: Use TTS component directly
        # if not pipeline.tts:
        #     raise HTTPException(status_code=503, detail="TTS not available")
        # 
        # audio_bytes = await pipeline.tts.synthesize(text)
        audio_bytes = b"TODO: Implement TTS synthesis"
        
        return Response(
            content=audio_bytes,
            media_type="audio/mpeg",
            headers={
                "Content-Disposition": f"attachment; filename=tts_output.mp3"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"TTS failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/debug/stt")
async def debug_stt(audio: UploadFile = File(...)):
    """
    TODO: Debug endpoint for testing STT component independently.
    
    Args:
        audio: Audio file to transcribe
        
    Returns:
        Transcription result
    """
    global pipeline
    
    if not pipeline:
        raise HTTPException(status_code=503, detail="Pipeline not initialized")
    
    try:
        audio_bytes = await audio.read()
        
        # TODO: Use STT component directly
        # if not pipeline.stt:
        #     raise HTTPException(status_code=503, detail="STT not available")
        #
        # transcription = await pipeline.stt.transcribe(audio_bytes)
        transcription = "TODO: Implement STT transcription"
        
        return {"transcription": transcription}
        
    except Exception as e:
        logger.error(f"STT debug failed: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    import sys
    
    # Check for port argument
    port = 8000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print(f"Invalid port number: {sys.argv[1]}")
            sys.exit(1)
    
    print(f"Starting Audio Support Agent API server on port {port}")
    print(f"Access the API docs at: http://localhost:{port}/docs")
    
    try:
        uvicorn.run(
            "src.api.server:app",
            host="0.0.0.0",
            port=port,
            reload=False,  # Disable auto-reload to avoid import issues
            log_level="info"
        )
    except OSError as e:
        if e.errno == 10013:  # Permission denied (port in use)
            print(f"❌ Port {port} is already in use. Try a different port:")
            print(f"   python -m src.api.server {port + 1}")
        else:
            print(f"❌ Server startup failed: {e}")
        sys.exit(1)