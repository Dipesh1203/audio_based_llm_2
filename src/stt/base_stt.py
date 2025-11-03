"""
Base Speech-to-Text (STT) Interface

This module defines the abstract base class for Speech-to-Text implementations.
Students should implement the concrete STT class by inheriting from this base class.

Recommended implementation: Deepgram API (free tier available)
Alternative options: OpenAI Whisper, AssemblyAI, or any other STT service
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any


class BaseSTT(ABC):
    """
    Abstract base class for Speech-to-Text implementations.
    
    This class defines the interface that all STT implementations must follow.
    Students should inherit from this class and implement the abstract methods.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the STT service.
        
        Args:
            config: Configuration dictionary containing API keys, model settings, etc.
                   Example: {"api_key": "your_api_key", "model": "nova-2"}
        """
        self.config = config or {}
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """
        Initialize the STT service (setup API clients, load models, etc.).
        This method should be called before using the STT service.
        
        Raises:
            Exception: If initialization fails
        """
        pass
    
    @abstractmethod
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> str:
        """
        Transcribe audio bytes to text.
        
        Args:
            audio_bytes: Raw audio data as bytes
            **kwargs: Additional parameters specific to the STT implementation
                     (e.g., language, model, formatting options)
        
        Returns:
            str: The transcribed text
            
        Raises:
            Exception: If transcription fails
        """
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """
        Cleanup resources (close connections, free memory, etc.).
        This method should be called when the STT service is no longer needed.
        """
        pass
    
    def is_ready(self) -> bool:
        """
        Check if the STT service is ready to use.
        
        Returns:
            bool: True if ready, False otherwise
        """
        return self.is_initialized


class STTService(BaseSTT):
    """
    Generic STT implementation template.
    
    Students should complete this implementation using their chosen STT service or pretrained model.
    
    API-based options:
    - Deepgram API (free tier, high accuracy): pip install deepgram-sdk
    - AssemblyAI (API-based): pip install assemblyai
    - Azure Speech Services: pip install azure-cognitiveservices-speech
    - Google Cloud Speech: pip install google-cloud-speech
    
    Pretrained model options (local inference):
    - OpenAI Whisper: pip install openai-whisper (various sizes: tiny, base, small, medium, large)
    - Wav2Vec2 models: pip install transformers torch (Facebook's pretrained models)
    - SpeechRecognition + offline engines: pip install SpeechRecognition pocketsphinx
    - Vosk models: pip install vosk (lightweight, supports many languages)
    - Coqui STT: pip install coqui-stt (open-source, pretrained models available)
    
    Input: audio_bytes (bytes) - Raw audio data
    Output: transcribed_text (str) - The text transcription
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.client = None
        # TODO: Initialize your chosen STT client/model
        # API-based examples:
        # - For Deepgram: from deepgram import DeepgramClient
        # - For AssemblyAI: import assemblyai
        # Pretrained model examples:
        # - For Whisper: import whisper
        # - For Transformers: from transformers import Wav2Vec2ForCTC, Wav2Vec2Processor
        # - For Vosk: import vosk
    
    async def initialize(self) -> None:
        """
        Initialize the STT service using OpenAI Whisper.
        
        This loads the Whisper model specified in config (default: 'base').
        Available models: tiny, base, small, medium, large
        Larger models = better accuracy but slower inference and more memory.
        """
        try:
            import whisper
            
            # Get model size from config (default: 'base' for good balance of speed/accuracy)
            model_name = self.config.get("model", "base")
            
            # Validate model name
            valid_models = ["tiny", "base", "small", "medium", "large"]
            if model_name not in valid_models:
                raise ValueError(f"Invalid model '{model_name}'. Valid options: {valid_models}")
            
            print(f"Loading Whisper model '{model_name}'...")
            
            # Load the Whisper model
            self.client = whisper.load_model(model_name)
            
            print(f"Whisper model '{model_name}' loaded successfully!")
            self.is_initialized = True
            
        except ImportError:
            raise ImportError("OpenAI Whisper not installed. Run: pip install openai-whisper")
        except Exception as e:
            self.is_initialized = False
            raise Exception(f"Failed to initialize Whisper STT: {str(e)}")
    
    async def transcribe(self, audio_bytes: bytes, **kwargs) -> str:
        """
        Transcribe audio bytes to text using OpenAI Whisper.
        
        Args:
            audio_bytes: Raw audio data in any format supported by Whisper
            **kwargs: Additional options:
                - language: Language code (e.g., 'en', 'es', 'fr') or None for auto-detect
                - temperature: Sampling temperature (0.0 = deterministic, higher = more random)
                - word_timestamps: Return word-level timestamps (default: False)
        
        Returns:
            str: The transcribed text
        """
        if not self.is_ready():
            raise RuntimeError("STT service not initialized. Call initialize() first.")
        
        try:
            import tempfile
            import os
            
            # Extract options from kwargs
            language = kwargs.get("language", None)  # Auto-detect if None
            temperature = kwargs.get("temperature", 0.0)  # Deterministic by default
            word_timestamps = kwargs.get("word_timestamps", False)
            
            # Create temporary file for audio data
            # Whisper can handle various formats (wav, mp3, mp4, etc.)
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                temp_file.write(audio_bytes)
                temp_file_path = temp_file.name
            
            try:
                # Transcribe using Whisper
                result = self.client.transcribe(
                    temp_file_path,
                    language=language,
                    temperature=temperature,
                    word_timestamps=word_timestamps
                )
                
                # Extract the transcribed text
                transcribed_text = result["text"].strip()
                
                # Log the transcription for debugging
                print(f"STT Transcription: '{transcribed_text}'")
                
                return transcribed_text
                
            finally:
                # Clean up temporary file
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                    
        except FileNotFoundError as e:
            # This usually means FFmpeg is not installed
            error_msg = (
                "FFmpeg not found. OpenAI Whisper requires FFmpeg for audio processing.\n"
                "Please install FFmpeg:\n"
                "  Windows: choco install ffmpeg  OR  winget install ffmpeg\n"
                "  Mac: brew install ffmpeg\n"
                "  Linux: sudo apt install ffmpeg\n"
                f"Original error: {str(e)}"
            )
            raise Exception(error_msg)
        except Exception as e:
            raise Exception(f"Transcription failed: {str(e)}")
    
    async def cleanup(self) -> None:
        """
        Cleanup STT service resources.
        
        Frees memory used by the Whisper model and resets the service state.
        """
        try:
            if self.client is not None:
                # Clear the Whisper model from memory
                del self.client
                self.client = None
                
                # Force garbage collection to free GPU/CPU memory
                import gc
                gc.collect()
                
                # If using CUDA, clear GPU cache
                try:
                    import torch
                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                except ImportError:
                    pass  # torch not available, skip GPU cleanup
                
                print("STT service cleaned up successfully")
            
            self.is_initialized = False
            
        except Exception as e:
            print(f"Warning during STT cleanup: {str(e)}")
            # Still reset the state even if cleanup fails
            self.client = None
            self.is_initialized = False