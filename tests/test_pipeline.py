"""
Test suite for the AudioSupportPipeline.

This module contains comprehensive tests for the complete audio support pipeline,
including initialization, audio processing, health checks, and cleanup.
"""

import asyncio
import pytest
import tempfile
import os
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import logging

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from pipeline import AudioSupportPipeline


class TestAudioSupportPipeline:
    """Test cases for the AudioSupportPipeline class."""
    
    @pytest.fixture
    def pipeline_config(self):
        """Create test configuration for pipeline."""
        return {
            "stt": {
                "model_size": "tiny",
                "device": "cpu"
            },
            "llm": {
                "model_name": "gpt-3.5-turbo",
                "temperature": 0.7
            },
            "tts": {
                "backend": "edge_tts",
                "voice": "en-US-AriaNeural"
            }
        }
    
    @pytest.fixture
    def pipeline(self, pipeline_config):
        """Create pipeline instance for testing."""
        return AudioSupportPipeline(config=pipeline_config)
    
    def test_pipeline_initialization(self, pipeline, pipeline_config):
        """Test pipeline initialization with configuration."""
        assert pipeline.config == pipeline_config
        assert not pipeline.is_initialized
        assert pipeline.stt is None
        assert pipeline.llm_agent is None
        assert pipeline.tts is None
        assert pipeline.logger is not None
    
    def test_pipeline_status_property(self, pipeline):
        """Test pipeline status property."""
        status = pipeline.status
        
        assert "initialized" in status
        assert "components" in status
        assert "configuration" in status
        
        assert status["initialized"] is False
        assert status["components"]["stt"]["loaded"] is False
        assert status["components"]["llm"]["loaded"] is False
        assert status["components"]["tts"]["loaded"] is False
    
    def test_get_supported_audio_formats(self, pipeline):
        """Test getting supported audio formats."""
        formats = pipeline.get_supported_audio_formats()
        
        assert "input" in formats
        assert "output" in formats
        assert "notes" in formats
        
        # Should return empty lists when components not loaded
        assert formats["input"] == []
        assert formats["output"] == []
    
    @pytest.mark.asyncio
    async def test_process_audio_not_initialized(self, pipeline):
        """Test that process_audio raises error when not initialized."""
        test_audio = b"fake_audio_data"
        
        with pytest.raises(RuntimeError, match="Pipeline not initialized"):
            await pipeline.process_audio(test_audio)
    
    @pytest.mark.asyncio
    async def test_health_check_not_initialized(self, pipeline):
        """Test health check when pipeline is not initialized."""
        health = await pipeline.health_check()
        
        assert health["pipeline_initialized"] is False
        assert health["status"] == "unhealthy"
        assert "Pipeline not initialized" in health["message"]
    
    @pytest.mark.asyncio
    @patch('src.stt.base_stt.STTService')
    @patch('src.llm.agent.CustomerSupportAgent')
    @patch('src.tts.base_tts.TTSService')
    async def test_initialize_success(self, mock_tts, mock_llm, mock_stt, pipeline):
        """Test successful pipeline initialization."""
        # Setup mocks
        mock_stt_instance = AsyncMock()
        mock_stt_instance.initialize.return_value = True
        mock_stt_instance.health_check.return_value = True
        mock_stt.return_value = mock_stt_instance
        
        mock_llm_instance = AsyncMock()
        mock_llm_instance.initialize.return_value = True
        mock_llm_instance.health_check.return_value = True
        mock_llm.return_value = mock_llm_instance
        
        mock_tts_instance = AsyncMock()
        mock_tts_instance.initialize.return_value = True
        mock_tts_instance.health_check.return_value = True
        mock_tts.return_value = mock_tts_instance
        
        # Test initialization
        result = await pipeline.initialize()
        
        assert result is True
        assert pipeline.is_initialized is True
        assert pipeline.stt is not None
        assert pipeline.llm_agent is not None
        assert pipeline.tts is not None
        
        # Verify initialization calls
        mock_stt_instance.initialize.assert_called_once()
        mock_llm_instance.initialize.assert_called_once()
        mock_tts_instance.initialize.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.stt.base_stt.STTService')
    async def test_initialize_stt_failure(self, mock_stt, pipeline):
        """Test pipeline initialization when STT fails."""
        # Setup mock to fail
        mock_stt_instance = AsyncMock()
        mock_stt_instance.initialize.side_effect = Exception("STT initialization failed")
        mock_stt.return_value = mock_stt_instance
        
        # Test initialization failure
        result = await pipeline.initialize()
        
        assert result is False
        assert pipeline.is_initialized is False
    
    @pytest.mark.asyncio
    @patch('src.stt.base_stt.STTService')
    @patch('src.llm.agent.CustomerSupportAgent')
    @patch('src.tts.base_tts.TTSService')
    async def test_process_audio_success(self, mock_tts, mock_llm, mock_stt, pipeline):
        """Test successful audio processing through complete pipeline."""
        # Setup mocks
        mock_stt_instance = AsyncMock()
        mock_stt_instance.initialize.return_value = True
        mock_stt_instance.health_check.return_value = True
        mock_stt_instance.transcribe.return_value = "Hello, I need help with my account"
        mock_stt.return_value = mock_stt_instance
        
        mock_llm_instance = AsyncMock()
        mock_llm_instance.initialize.return_value = True
        mock_llm_instance.health_check.return_value = True
        mock_llm_instance.process_query.return_value = "I'd be happy to help you with your account. What specific issue are you experiencing?"
        mock_llm.return_value = mock_llm_instance
        
        mock_tts_instance = AsyncMock()
        mock_tts_instance.initialize.return_value = True
        mock_tts_instance.health_check.return_value = True
        mock_tts_instance.synthesize.return_value = b"generated_audio_response"
        mock_tts.return_value = mock_tts_instance
        
        # Initialize pipeline
        await pipeline.initialize()
        
        # Test audio processing
        test_audio = b"input_audio_data"
        result_audio = await pipeline.process_audio(test_audio)
        
        assert result_audio == b"generated_audio_response"
        
        # Verify method calls
        mock_stt_instance.transcribe.assert_called_once_with(test_audio)
        mock_llm_instance.process_query.assert_called_once_with("Hello, I need help with my account")
        mock_tts_instance.synthesize.assert_called_once_with("I'd be happy to help you with your account. What specific issue are you experiencing?")
    
    @pytest.mark.asyncio
    @patch('src.stt.base_stt.STTService')
    @patch('src.llm.agent.CustomerSupportAgent')
    @patch('src.tts.base_tts.TTSService')
    async def test_process_audio_empty_stt(self, mock_tts, mock_llm, mock_stt, pipeline):
        """Test audio processing when STT returns empty text."""
        # Setup mocks
        mock_stt_instance = AsyncMock()
        mock_stt_instance.initialize.return_value = True
        mock_stt_instance.health_check.return_value = True
        mock_stt_instance.transcribe.return_value = ""  # Empty transcription
        mock_stt.return_value = mock_stt_instance
        
        mock_llm_instance = AsyncMock()
        mock_llm_instance.initialize.return_value = True
        mock_llm_instance.health_check.return_value = True
        mock_llm_instance.process_query.return_value = "Could you please repeat that?"
        mock_llm.return_value = mock_llm_instance
        
        mock_tts_instance = AsyncMock()
        mock_tts_instance.initialize.return_value = True
        mock_tts_instance.health_check.return_value = True
        mock_tts_instance.synthesize.return_value = b"fallback_audio"
        mock_tts.return_value = mock_tts_instance
        
        # Initialize pipeline
        await pipeline.initialize()
        
        # Test audio processing with empty STT
        test_audio = b"unclear_audio_data"
        result_audio = await pipeline.process_audio(test_audio)
        
        assert result_audio == b"fallback_audio"
        
        # Verify fallback text was used
        mock_llm_instance.process_query.assert_called_once_with("I didn't catch that. Could you please repeat your question?")
    
    @pytest.mark.asyncio
    @patch('src.stt.base_stt.STTService')
    @patch('src.llm.agent.CustomerSupportAgent')
    @patch('src.tts.base_tts.TTSService')
    async def test_health_check_all_healthy(self, mock_tts, mock_llm, mock_stt, pipeline):
        """Test health check when all components are healthy."""
        # Setup mocks
        mock_stt_instance = AsyncMock()
        mock_stt_instance.initialize.return_value = True
        mock_stt_instance.health_check.return_value = True
        mock_stt.return_value = mock_stt_instance
        
        mock_llm_instance = AsyncMock()
        mock_llm_instance.initialize.return_value = True
        mock_llm_instance.health_check.return_value = True
        mock_llm.return_value = mock_llm_instance
        
        mock_tts_instance = AsyncMock()
        mock_tts_instance.initialize.return_value = True
        mock_tts_instance.health_check.return_value = True
        mock_tts_instance.current_backend = "edge_tts"
        mock_tts.return_value = mock_tts_instance
        
        # Initialize pipeline
        await pipeline.initialize()
        
        # Test health check
        health = await pipeline.health_check()
        
        assert health["pipeline_initialized"] is True
        assert health["status"] == "healthy"
        assert health["message"] == "All components operational"
        
        assert health["components"]["stt"]["status"] == "healthy"
        assert health["components"]["llm"]["status"] == "healthy"
        assert health["components"]["tts"]["status"] == "healthy"
    
    @pytest.mark.asyncio
    @patch('src.stt.base_stt.STTService')
    @patch('src.llm.agent.CustomerSupportAgent')
    @patch('src.tts.base_tts.TTSService')
    async def test_cleanup_success(self, mock_tts, mock_llm, mock_stt, pipeline):
        """Test successful pipeline cleanup."""
        # Setup mocks
        mock_stt_instance = AsyncMock()
        mock_stt_instance.initialize.return_value = True
        mock_stt_instance.health_check.return_value = True
        mock_stt.return_value = mock_stt_instance
        
        mock_llm_instance = AsyncMock()
        mock_llm_instance.initialize.return_value = True
        mock_llm_instance.health_check.return_value = True
        mock_llm.return_value = mock_llm_instance
        
        mock_tts_instance = AsyncMock()
        mock_tts_instance.initialize.return_value = True
        mock_tts_instance.health_check.return_value = True
        mock_tts.return_value = mock_tts_instance
        
        # Initialize pipeline
        await pipeline.initialize()
        assert pipeline.is_initialized is True
        
        # Test cleanup
        await pipeline.cleanup()
        
        assert pipeline.is_initialized is False
        assert pipeline.stt is None
        assert pipeline.llm_agent is None
        assert pipeline.tts is None
        
        # Verify cleanup calls
        mock_stt_instance.cleanup.assert_called_once()
        mock_llm_instance.cleanup.assert_called_once()
        mock_tts_instance.cleanup.assert_called_once()


def test_pipeline_creation_with_custom_config():
    """Test pipeline creation with custom configuration."""
    custom_config = {
        "stt": {"model_size": "large"},
        "llm": {"temperature": 0.5},
        "tts": {"backend": "elevenlabs"}
    }
    
    pipeline = AudioSupportPipeline(config=custom_config)
    assert pipeline.config == custom_config


def test_pipeline_creation_with_default_config():
    """Test pipeline creation with default configuration."""
    pipeline = AudioSupportPipeline()
    
    assert "stt" in pipeline.config
    assert "llm" in pipeline.config
    assert "tts" in pipeline.config


if __name__ == "__main__":
    # Run basic test
    async def basic_test():
        pipeline = AudioSupportPipeline()
        status = pipeline.status
        print("Pipeline Status:", status)
        
        formats = pipeline.get_supported_audio_formats()
        print("Supported Formats:", formats)
        
        health = await pipeline.health_check()
        print("Health Check:", health)
    
    asyncio.run(basic_test())
    print("Basic pipeline tests completed!")