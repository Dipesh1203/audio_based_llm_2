"""
Audio Customer Support Agent Pipeline

This module orchestrates the complete STT -> LLM -> TTS pipeline.
Students should complete the implementation to connect all components.
"""

import asyncio
import logging
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass

from src.stt.base_stt import BaseSTT, STTService
from src.llm.agent import BaseAgent, CustomerSupportAgent
from src.tts.base_tts import BaseTTS, TTSService


@dataclass
class PipelineConfig:
    """Configuration for the audio support pipeline."""
    stt_config: Dict[str, Any]
    llm_config: Dict[str, Any]
    tts_config: Dict[str, Any]
    enable_logging: bool = True


class AudioSupportPipeline:
    """
    Main pipeline class that orchestrates STT -> LLM -> TTS flow.
    
    This class manages the entire audio processing pipeline for customer support.
    Students should complete the implementation to make it fully functional.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the audio support pipeline.
        
        Args:
            config: Optional pipeline configuration. If None, uses default configuration.
        """
        # Set default configuration if none provided
        if config is None:
            config = {
                "stt": {
                    "model_size": "base",
                    "device": "cpu",
                    "language": "en"
                },
                "llm": {
                    "model_name": "gpt-3.5-turbo",
                    "temperature": 0.7,
                    "max_tokens": 150
                },
                "tts": {
                    "backend": "edge_tts",
                    "voice": "en-US-AriaNeural",
                    "rate": "+0%",
                    "volume": "+0%"
                },
                "logging": {
                    "level": "INFO",
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
                }
            }
        
        self.config = config
        self.stt: Optional[BaseSTT] = None
        self.llm_agent: Optional[BaseAgent] = None
        self.tts: Optional[BaseTTS] = None
        self.is_initialized = False
        
        # Setup logging
        logging_config = config.get("logging", {})
        log_level = logging_config.get("level", "INFO")
        log_format = logging_config.get("format", "%(asctime)s - %(name)s - %(levelname)s - %(message)s")
        
        logging.basicConfig(level=getattr(logging, log_level), format=log_format)
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self) -> bool:
        """
        Initialize all pipeline components.
        
        Steps:
        1. Initialize STT service
        2. Initialize LLM agent  
        3. Initialize TTS service
        4. Verify all components are healthy
        
        Returns:
            bool: True if initialization successful, False otherwise
        
        Raises:
            Exception: If any component fails to initialize
        """
        try:
            self.logger.info("Initializing Audio Support Pipeline...")
            
            # Initialize STT
            self.logger.info("Initializing STT service...")
            self.stt = STTService(self.config["stt"])
            await self.stt.initialize()
            self.logger.info(f"STT service initialized: {self.stt.is_ready()}")
            
            # Initialize LLM Agent
            self.logger.info("Initializing LLM agent...")
            self.llm_agent = CustomerSupportAgent(self.config["llm"])
            await self.llm_agent.initialize()
            self.logger.info(f"LLM agent initialized: {self.llm_agent.is_initialized}")
            
            # Initialize TTS
            self.logger.info("Initializing TTS service...")
            self.tts = TTSService(self.config["tts"])
            await self.tts.initialize()
            self.logger.info(f"TTS service initialized: {self.tts.is_ready()}")
            
            # Verify all components are ready
            stt_healthy = await self.stt.health_check()
            llm_healthy = await self.llm_agent.health_check()
            tts_healthy = await self.tts.health_check()
            
            if stt_healthy and llm_healthy and tts_healthy:
                self.is_initialized = True
                self.logger.info("Pipeline initialized successfully!")
                self.logger.info(f"All components are healthy")
                return True
            else:
                failed_components = []
                if not stt_healthy:
                    failed_components.append("STT")
                if not llm_healthy:
                    failed_components.append("LLM")
                if not tts_healthy:
                    failed_components.append("TTS")
                raise RuntimeError(f"Pipeline components failed to initialize: {failed_components}")
            
        except Exception as e:
            self.logger.error(f"Pipeline initialization failed: {str(e)}")
            await self.cleanup()
            return False
    
    async def process_audio(self, audio_bytes: bytes, **kwargs) -> bytes:
        """
        Process audio input through the complete pipeline.
        
        This is the main method that handles the STT -> LLM -> TTS flow.
        
        Args:
            audio_bytes: Input audio data
            **kwargs: Additional parameters for processing
            
        Returns:
            bytes: Response audio data
            
        Raises:
            RuntimeError: If pipeline is not initialized
            Exception: If processing fails at any stage
        """
        if not self.is_initialized:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")
        
        try:
            pipeline_start_time = asyncio.get_event_loop().time()
            
            # Step 1 - Speech to Text
            self.logger.info("Step 1/3: Converting speech to text...")
            stt_start_time = asyncio.get_event_loop().time()
            
            text_input = await self.stt.transcribe(audio_bytes, **kwargs)
            
            stt_duration = asyncio.get_event_loop().time() - stt_start_time
            self.logger.info(f"STT completed in {stt_duration:.2f}s - Transcribed: '{text_input}'")
            
            if not text_input or not text_input.strip():
                self.logger.warning("STT returned empty text, using fallback response")
                text_input = "I didn't catch that. Could you please repeat your question?"
            
            # Step 2 - Process with LLM Agent
            self.logger.info("Step 2/3: Processing query with LLM agent...")
            llm_start_time = asyncio.get_event_loop().time()
            
            agent_response = await self.llm_agent.process_query(text_input, **kwargs)
            
            llm_duration = asyncio.get_event_loop().time() - llm_start_time
            self.logger.info(f"LLM completed in {llm_duration:.2f}s - Response: '{agent_response[:100]}{'...' if len(agent_response) > 100 else ''}'")
            
            if not agent_response or not agent_response.strip():
                self.logger.warning("LLM returned empty response, using fallback")
                agent_response = "I apologize, but I'm having trouble processing your request right now. Please try again or contact our support team for assistance."
            
            # Step 3 - Text to Speech
            self.logger.info("Step 3/3: Converting response to speech...")
            tts_start_time = asyncio.get_event_loop().time()
            
            response_audio = await self.tts.synthesize(agent_response, **kwargs)
            
            tts_duration = asyncio.get_event_loop().time() - tts_start_time
            total_duration = asyncio.get_event_loop().time() - pipeline_start_time
            
            self.logger.info(f"TTS completed in {tts_duration:.2f}s - Generated {len(response_audio)} bytes of audio")
            self.logger.info(f"Complete pipeline processed in {total_duration:.2f}s (STT: {stt_duration:.2f}s, LLM: {llm_duration:.2f}s, TTS: {tts_duration:.2f}s)")
            
            return response_audio
            
        except Exception as e:
            self.logger.error(f"Pipeline processing failed: {str(e)}")
            # Generate error response audio
            try:
                error_message = "I apologize, but I encountered an error processing your request. Please try again."
                error_audio = await self.tts.synthesize(error_message)
                return error_audio
            except Exception as tts_error:
                self.logger.error(f"Failed to generate error response audio: {tts_error}")
                raise e
    
    async def process_text(self, text_input: str, **kwargs) -> Tuple[str, bytes]:
        """
        TODO: Process text input (useful for testing without STT).
        
        Args:
            text_input: Text query from user
            **kwargs: Additional parameters
            
        Returns:
            Tuple[str, bytes]: (agent_response_text, response_audio)
        """
        if not self.is_initialized:
            raise RuntimeError("Pipeline not initialized. Call initialize() first.")
        
        try:
            # TODO: Process with LLM Agent
            self.logger.info(f"Processing text query: {text_input}")
            # agent_response = await self.llm_agent.process_query(text_input, **kwargs)
            agent_response = "TODO: Implement LLM processing"
            
            # TODO: Convert to speech
            # response_audio = await self.tts.synthesize(agent_response, **kwargs)
            response_audio = b"TODO: Implement TTS synthesis"
            
            return agent_response, response_audio
            
        except Exception as e:
            self.logger.error(f"Text processing failed: {str(e)}")
            raise
    
    async def health_check(self) -> dict:
        """
        Perform health check on all pipeline components.
        
        Returns:
            dict: Health status of each component
        """
        health_status = {
            "pipeline_initialized": self.is_initialized,
            "timestamp": asyncio.get_event_loop().time(),
            "components": {}
        }
        
        if not self.is_initialized:
            health_status["status"] = "unhealthy"
            health_status["message"] = "Pipeline not initialized"
            return health_status
        
        # Check STT health
        try:
            stt_healthy = await self.stt.health_check()
            health_status["components"]["stt"] = {
                "status": "healthy" if stt_healthy else "unhealthy",
                "service": "OpenAI Whisper"
            }
        except Exception as e:
            health_status["components"]["stt"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Check LLM health
        try:
            llm_healthy = await self.llm_agent.health_check()
            health_status["components"]["llm"] = {
                "status": "healthy" if llm_healthy else "unhealthy",
                "service": "LangChain Agent"
            }
        except Exception as e:
            health_status["components"]["llm"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Check TTS health
        try:
            tts_healthy = await self.tts.health_check()
            health_status["components"]["tts"] = {
                "status": "healthy" if tts_healthy else "unhealthy",
                "service": f"TTS ({self.tts.current_backend})"
            }
        except Exception as e:
            health_status["components"]["tts"] = {
                "status": "unhealthy",
                "error": str(e)
            }
        
        # Overall health status
        all_healthy = all(
            comp.get("status") == "healthy" 
            for comp in health_status["components"].values()
        )
        
        health_status["status"] = "healthy" if all_healthy else "unhealthy"
        
        if all_healthy:
            health_status["message"] = "All components operational"
        else:
            unhealthy_components = [
                name for name, comp in health_status["components"].items()
                if comp.get("status") != "healthy"
            ]
            health_status["message"] = f"Issues with: {', '.join(unhealthy_components)}"
        
        return health_status
    
    async def cleanup(self) -> None:
        """
        Clean up all pipeline components and resources.
        
        This method should be called before shutting down the application
        to properly release resources and close connections.
        """
        self.logger.info("Starting pipeline cleanup...")
        
        cleanup_errors = []
        
        # Cleanup STT
        if self.stt:
            try:
                await self.stt.cleanup()
                self.logger.info("STT cleanup completed")
            except Exception as e:
                error_msg = f"STT cleanup failed: {str(e)}"
                self.logger.error(error_msg)
                cleanup_errors.append(error_msg)
        
        # Cleanup LLM Agent
        if self.llm_agent:
            try:
                await self.llm_agent.cleanup()
                self.logger.info("LLM agent cleanup completed")
            except Exception as e:
                error_msg = f"LLM agent cleanup failed: {str(e)}"
                self.logger.error(error_msg)
                cleanup_errors.append(error_msg)
        
        # Cleanup TTS
        if self.tts:
            try:
                await self.tts.cleanup()
                self.logger.info("TTS cleanup completed")
            except Exception as e:
                error_msg = f"TTS cleanup failed: {str(e)}"
                self.logger.error(error_msg)
                cleanup_errors.append(error_msg)
        
        # Reset components and state
        self.stt = None
        self.llm_agent = None
        self.tts = None
        self.is_initialized = False
        
        if cleanup_errors:
            self.logger.warning(f"Pipeline cleanup completed with {len(cleanup_errors)} errors")
            for error in cleanup_errors:
                self.logger.warning(f"  - {error}")
        else:
            self.logger.info("Pipeline cleanup completed successfully")
    
    @property
    def status(self) -> dict:
        """
        Get current pipeline status and configuration.
        
        Returns:
            dict: Pipeline status information
        """
        return {
            "initialized": self.is_initialized,
            "components": {
                "stt": {
                    "loaded": self.stt is not None,
                    "service": "OpenAI Whisper" if self.stt else None
                },
                "llm": {
                    "loaded": self.llm_agent is not None,
                    "service": "LangChain Agent" if self.llm_agent else None
                },
                "tts": {
                    "loaded": self.tts is not None,
                    "service": f"TTS ({self.tts.current_backend})" if self.tts else None
                }
            },
            "configuration": self.config
        }
    
    def get_supported_audio_formats(self) -> dict:
        """
        Get supported audio formats for input and output.
        
        Returns:
            dict: Supported formats information
        """
        input_formats = []
        output_formats = []
        
        if self.stt:
            # Whisper supports many formats through FFmpeg
            input_formats = ["wav", "mp3", "m4a", "flac", "ogg", "webm", "mp4"]
        
        if self.tts:
            if hasattr(self.tts, 'get_supported_formats'):
                output_formats = self.tts.get_supported_formats()
            else:
                # Default supported formats
                output_formats = ["wav", "mp3"]
        
        return {
            "input": input_formats,
            "output": output_formats,
            "notes": {
                "input": "Supported through FFmpeg conversion",
                "output": "Depends on TTS backend configuration"
            }
        }


async def create_pipeline(
    stt_config: Dict[str, Any],
    llm_config: Dict[str, Any],
    tts_config: Dict[str, Any],
    enable_logging: bool = True
) -> AudioSupportPipeline:
    """
    TODO: Factory function to create and initialize a pipeline.
    
    Args:
        stt_config: STT configuration
        llm_config: LLM configuration  
        tts_config: TTS configuration
        enable_logging: Whether to enable logging
        
    Returns:
        AudioSupportPipeline: Initialized pipeline instance
    """
    config = PipelineConfig(
        stt_config=stt_config,
        llm_config=llm_config,
        tts_config=tts_config,
        enable_logging=enable_logging
    )
    
    pipeline = AudioSupportPipeline(config)
    await pipeline.initialize()
    
    return pipeline


if __name__ == "__main__":
    """
    Example usage of the pipeline.
    Students can use this for testing their implementation.
    """
    async def main():
        # TODO: Example configuration - replace with your chosen services
        stt_config = {
            # Configure your chosen STT service
            "api_key": "your_stt_api_key",
            "model": "your_chosen_model"
        }
        
        llm_config = {
            # Configure your chosen LLM service
            "api_key": "your_llm_api_key",
            "model": "your_chosen_model",
            "temperature": 0.7
        }
        
        tts_config = {
            # Configure your chosen TTS service
            "api_key": "your_tts_api_key",
            "voice_id": "your_chosen_voice"
        }
        
        # TODO: Create and test pipeline
        # pipeline = await create_pipeline(stt_config, llm_config, tts_config)
        
        # TODO: Test with text input
        # response_text, response_audio = await pipeline.process_text("Hello, I need help with my order")
        # print(f"Response: {response_text}")
        
        # TODO: Cleanup
        # await pipeline.cleanup()
        
        print("Pipeline example completed. Implement the TODOs to make it functional!")
    
    asyncio.run(main())