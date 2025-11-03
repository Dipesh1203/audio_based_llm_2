"""
Base Text-to-Speech (TTS) Interface

This module defines the abstract base class for Text-to-Speech implementations.
Students should implement the concrete TTS class by inheriting from this base class.

Recommended implementation: ElevenLabs API (free tier available)
Alternative options: OpenTTS, gTTS, Azure Speech Services, or any other TTS service
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
import io


class BaseTTS(ABC):
    """
    Abstract base class for Text-to-Speech implementations.
    
    This class defines the interface that all TTS implementations must follow.
    Students should inherit from this class and implement the abstract methods.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the TTS service.
        
        Args:
            config: Configuration dictionary containing API keys, voice settings, etc.
                   Example: {"api_key": "your_api_key", "voice_id": "voice_id", "model": "eleven_turbo_v2"}
        """
        self.config = config or {}
        self.is_initialized = False
    
    @abstractmethod
    async def initialize(self) -> None:
        """
        Initialize the TTS service (setup API clients, load models, etc.).
        This method should be called before using the TTS service.
        
        Raises:
            Exception: If initialization fails
        """
        pass
    
    @abstractmethod
    async def synthesize(self, text: str, **kwargs) -> bytes:
        """
        Convert text to speech audio bytes.
        
        Args:
            text: Text to convert to speech
            **kwargs: Additional parameters specific to the TTS implementation
                     (e.g., voice_id, speed, pitch, format)
        
        Returns:
            bytes: Audio data as bytes (typically MP3 or WAV format)
            
        Raises:
            Exception: If synthesis fails
        """
        pass
    
    @abstractmethod
    async def synthesize_stream(self, text: str, **kwargs) -> io.BytesIO:
        """
        Convert text to speech with streaming support.
        
        Args:
            text: Text to convert to speech
            **kwargs: Additional parameters for streaming
        
        Returns:
            io.BytesIO: Streaming audio data
            
        Raises:
            Exception: If streaming synthesis fails
        """
        pass
    
    @abstractmethod
    async def cleanup(self) -> None:
        """
        Cleanup resources (close connections, free memory, etc.).
        This method should be called when the TTS service is no longer needed.
        """
        pass
    
    def is_ready(self) -> bool:
        """
        Check if the TTS service is ready to use.
        
        Returns:
            bool: True if ready, False otherwise
        """
        return self.is_initialized


class TTSService(BaseTTS):
    """
    Generic TTS implementation template.
    
    Students should complete this implementation using their chosen TTS service or pretrained model.
    
    API-based options:
    - ElevenLabs API (free tier, high quality): pip install elevenlabs
    - OpenAI TTS API (high quality): included in openai package
    - Azure Speech Services: pip install azure-cognitiveservices-speech
    - Google Cloud Text-to-Speech: pip install google-cloud-texttospeech
    - Amazon Polly: pip install boto3
    
    Pretrained model options (local inference):
    - Coqui TTS: pip install TTS (various pretrained models: Tacotron2, VITS, etc.)
    - Parler TTS: pip install parler-tts (Hugging Face pretrained models)
    - Bark: pip install bark (Suno's generative audio model)
    - Edge TTS: pip install edge-tts (free Microsoft voices, no training needed)
    - Festival: pip install festival (classic speech synthesis)
    - eSpeak: pip install espeak (lightweight, many languages)
    - Piper: pip install piper-tts (fast neural TTS)
    
    Input: text (str) - Text to convert to speech
    Output: audio_bytes (bytes) - Audio data (typically MP3 or WAV)
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.client = None
        self.voice_id = None
        self.voice = None
        self.model = None
        self.backend = None
        # TODO: Initialize your chosen TTS client/model
        # API-based examples:
        # - For ElevenLabs: from elevenlabs import ElevenLabs
        # - For OpenAI: from openai import OpenAI
        # Pretrained model examples:
        # - For Coqui TTS: from TTS.api import TTS
        # - For Parler TTS: from parler_tts import ParlerTTSForConditionalGeneration
        # - For Bark: import bark
        # - For Edge TTS: import edge_tts
    
    async def initialize(self) -> None:
        """
        Initialize the TTS service with support for multiple backends.
        
        Supports:
        - Edge TTS (free Microsoft voices) - Default, no API key needed
        - ElevenLabs (premium quality) - Requires API key
        
        Configuration:
        - backend: "edge" (default) or "elevenlabs"
        - api_key: Required for ElevenLabs
        - voice: Voice selection (backend-specific)
        """
        try:
            # Determine backend from config
            backend = self.config.get("backend", "edge").lower()
            
            if backend == "edge":
                await self._initialize_edge_tts()
            elif backend == "elevenlabs":
                await self._initialize_elevenlabs()
            else:
                raise ValueError(f"Unsupported TTS backend: {backend}")
                
            self.backend = backend
            self.is_initialized = True
            print(f"TTS service initialized with {backend} backend")
            
        except Exception as e:
            self.is_initialized = False
            raise Exception(f"Failed to initialize TTS service: {str(e)}")
    
    async def _initialize_edge_tts(self) -> None:
        """Initialize Edge TTS (free Microsoft voices)."""
        try:
            import edge_tts
            
            # Set default voice if not specified
            self.voice = self.config.get("voice", "en-US-AriaNeural")
            
            # Validate voice by getting available voices
            voices = await edge_tts.list_voices()
            voice_names = [voice["Name"] for voice in voices]
            
            if self.voice not in voice_names:
                print(f"Warning: Voice '{self.voice}' not found. Using default 'en-US-AriaNeural'")
                self.voice = "en-US-AriaNeural"
            
            self.client = "edge_tts"  # Edge TTS doesn't need a client object
            print(f"Edge TTS initialized with voice: {self.voice}")
            
        except ImportError:
            raise ImportError("Edge TTS not installed. Run: pip install edge-tts")
    
    async def _initialize_elevenlabs(self) -> None:
        """Initialize ElevenLabs TTS (premium quality)."""
        try:
            from elevenlabs import ElevenLabs
            
            # Get API key from config or environment
            api_key = self.config.get("api_key")
            if not api_key:
                import os
                api_key = os.getenv("ELEVENLABS_API_KEY") or os.getenv("TTS_API_KEY")
            
            if not api_key:
                raise ValueError("ElevenLabs API key not provided. Set 'api_key' in config or ELEVENLABS_API_KEY environment variable.")
            
            # Initialize ElevenLabs client
            self.client = ElevenLabs(api_key=api_key)
            
            # Set voice ID (default to Rachel voice)
            self.voice_id = self.config.get("voice_id", "21m00Tcm4TlvDq8ikWAM")
            self.model = self.config.get("model", "eleven_turbo_v2_5")
            
            # Test the connection by getting voices
            try:
                voices = self.client.voices.get_all()
                print(f"ElevenLabs initialized with {len(voices.voices)} available voices")
                print(f"Using voice ID: {self.voice_id}, model: {self.model}")
            except Exception as e:
                print(f"Warning: Could not verify ElevenLabs connection: {e}")
            
        except ImportError:
            raise ImportError("ElevenLabs not installed. Run: pip install elevenlabs")
    
    async def synthesize(self, text: str, **kwargs) -> bytes:
        """
        Convert text to speech using the configured TTS backend.
        
        Args:
            text: Text to convert to speech
            **kwargs: Additional parameters:
                - rate: Speech rate adjustment (Edge TTS: +/-50%, ElevenLabs: model dependent)
                - pitch: Pitch adjustment (Edge TTS only)
                - voice_id: Override voice for this synthesis (ElevenLabs)
                - model: Override model for this synthesis (ElevenLabs)
        
        Returns:
            bytes: Audio data (MP3 format)
        """
        if not self.is_ready():
            raise RuntimeError("TTS service not initialized. Call initialize() first.")
        
        if not text.strip():
            raise ValueError("Text cannot be empty")
        
        try:
            if self.backend == "edge":
                return await self._synthesize_edge(text, **kwargs)
            elif self.backend == "elevenlabs":
                return await self._synthesize_elevenlabs(text, **kwargs)
            else:
                raise ValueError(f"Unknown backend: {self.backend}")
                
        except Exception as e:
            raise Exception(f"Text-to-speech synthesis failed: {str(e)}")
    
    async def _synthesize_edge(self, text: str, **kwargs) -> bytes:
        """Synthesize speech using Edge TTS."""
        import edge_tts
        
        # Get voice and speech parameters
        voice = kwargs.get("voice", self.voice)
        rate = kwargs.get("rate", "+0%")  # Speech rate: +/-50%
        pitch = kwargs.get("pitch", "+0Hz")  # Pitch adjustment
        
        # Create SSML if rate or pitch specified
        if rate != "+0%" or pitch != "+0Hz":
            ssml_text = f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><voice name="{voice}"><prosody rate="{rate}" pitch="{pitch}">{text}</prosody></voice></speak>'
            communicate = edge_tts.Communicate(ssml_text, voice)
        else:
            communicate = edge_tts.Communicate(text, voice)
        
        # Collect audio data
        audio_bytes = b""
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_bytes += chunk["data"]
        
        if not audio_bytes:
            raise Exception("No audio data generated by Edge TTS")
        
        print(f"Edge TTS synthesized {len(audio_bytes)} bytes of audio")
        return audio_bytes
    
    async def _synthesize_elevenlabs(self, text: str, **kwargs) -> bytes:
        """Synthesize speech using ElevenLabs."""
        # Get parameters with fallbacks
        voice_id = kwargs.get("voice_id", self.voice_id)
        model = kwargs.get("model", self.model)
        
        try:
            # Use streaming for efficiency
            audio_stream = self.client.text_to_speech.stream(
                text=text,
                voice_id=voice_id,
                model=model
            )
            
            # Collect audio chunks
            audio_bytes = b""
            for chunk in audio_stream:
                audio_bytes += chunk
            
            if not audio_bytes:
                raise Exception("No audio data generated by ElevenLabs")
            
            print(f"ElevenLabs synthesized {len(audio_bytes)} bytes of audio")
            return audio_bytes
            
        except Exception as e:
            # Fallback to non-streaming if streaming fails
            try:
                response = self.client.text_to_speech.generate(
                    text=text,
                    voice_id=voice_id,
                    model=model
                )
                audio_bytes = b"".join(response)
                print(f"ElevenLabs synthesized {len(audio_bytes)} bytes of audio (fallback)")
                return audio_bytes
            except Exception as fallback_error:
                raise Exception(f"ElevenLabs synthesis failed: {str(e)}. Fallback also failed: {str(fallback_error)}")
    
    async def synthesize_stream(self, text: str, **kwargs) -> io.BytesIO:
        """
        Convert text to speech with streaming support for real-time playback.
        
        Args:
            text: Text to convert to speech
            **kwargs: Additional parameters passed to synthesize()
        
        Returns:
            io.BytesIO: Audio stream buffer ready for playback
        """
        if not self.is_ready():
            raise RuntimeError("TTS service not initialized")
        
        try:
            if self.backend == "edge":
                return await self._synthesize_stream_edge(text, **kwargs)
            elif self.backend == "elevenlabs":
                return await self._synthesize_stream_elevenlabs(text, **kwargs)
            else:
                # Fallback to regular synthesis
                audio_data = await self.synthesize(text, **kwargs)
                audio_buffer = io.BytesIO(audio_data)
                audio_buffer.seek(0)
                return audio_buffer
                
        except Exception as e:
            raise Exception(f"Streaming TTS synthesis failed: {str(e)}")
    
    async def _synthesize_stream_edge(self, text: str, **kwargs) -> io.BytesIO:
        """Stream synthesis using Edge TTS."""
        import edge_tts
        
        voice = kwargs.get("voice", self.voice)
        rate = kwargs.get("rate", "+0%")
        pitch = kwargs.get("pitch", "+0Hz")
        
        # Create communicate object
        if rate != "+0%" or pitch != "+0Hz":
            ssml_text = f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="en-US"><voice name="{voice}"><prosody rate="{rate}" pitch="{pitch}">{text}</prosody></voice></speak>'
            communicate = edge_tts.Communicate(ssml_text, voice)
        else:
            communicate = edge_tts.Communicate(text, voice)
        
        # Stream audio into buffer
        audio_buffer = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_buffer.write(chunk["data"])
        
        audio_buffer.seek(0)
        return audio_buffer
    
    async def _synthesize_stream_elevenlabs(self, text: str, **kwargs) -> io.BytesIO:
        """Stream synthesis using ElevenLabs."""
        voice_id = kwargs.get("voice_id", self.voice_id)
        model = kwargs.get("model", self.model)
        
        try:
            # Use ElevenLabs streaming
            audio_stream = self.client.text_to_speech.stream(
                text=text,
                voice_id=voice_id,
                model=model
            )
            
            audio_buffer = io.BytesIO()
            for chunk in audio_stream:
                audio_buffer.write(chunk)
            
            audio_buffer.seek(0)
            return audio_buffer
            
        except Exception:
            # Fallback to regular synthesis
            audio_data = await self._synthesize_elevenlabs(text, **kwargs)
            audio_buffer = io.BytesIO(audio_data)
            audio_buffer.seek(0)
            return audio_buffer
    
    async def cleanup(self) -> None:
        """
        Cleanup TTS service resources.
        
        Properly disposes of clients and resets service state.
        """
        try:
            if hasattr(self, 'client') and self.client is not None:
                # ElevenLabs client cleanup
                if self.backend == "elevenlabs" and hasattr(self.client, 'close'):
                    try:
                        self.client.close()
                    except Exception as e:
                        print(f"Warning during ElevenLabs client cleanup: {e}")
                
                self.client = None
            
            # Reset all attributes
            if hasattr(self, 'voice'):
                self.voice = None
            if hasattr(self, 'voice_id'):
                self.voice_id = None
            if hasattr(self, 'model'):
                self.model = None
            if hasattr(self, 'backend'):
                self.backend = None
            
            self.is_initialized = False
            print("TTS service cleaned up successfully")
            
        except Exception as e:
            print(f"Warning during TTS cleanup: {str(e)}")
            # Still reset the state even if cleanup fails
            self.client = None
            self.is_initialized = False

    async def get_available_voices(self) -> List[Dict[str, Any]]:
        """
        Get list of available voices for the current TTS backend.
        
        Returns:
            List of voice information dictionaries
        """
        if not self.is_ready():
            raise RuntimeError("TTS service not initialized")
        
        try:
            if self.backend == "edge":
                return await self._get_edge_voices()
            elif self.backend == "elevenlabs":
                return await self._get_elevenlabs_voices()
            else:
                return []
                
        except Exception as e:
            print(f"Warning: Could not get available voices: {e}")
            return []
    
    async def _get_edge_voices(self) -> List[Dict[str, Any]]:
        """Get available Edge TTS voices."""
        import edge_tts
        
        try:
            voices = await edge_tts.list_voices()
            
            # Format voice information
            formatted_voices = []
            for voice in voices:
                formatted_voices.append({
                    "id": voice.get("Name", ""),
                    "name": voice.get("FriendlyName", ""),
                    "gender": voice.get("Gender", ""),
                    "locale": voice.get("Locale", ""),
                    "language": voice.get("Locale", "").split("-")[0] if voice.get("Locale") else "",
                    "backend": "edge"
                })
            
            return formatted_voices
            
        except Exception as e:
            print(f"Error getting Edge TTS voices: {e}")
            return []
    
    async def _get_elevenlabs_voices(self) -> List[Dict[str, Any]]:
        """Get available ElevenLabs voices."""
        try:
            voices_response = self.client.voices.get_all()
            
            # Format voice information
            formatted_voices = []
            for voice in voices_response.voices:
                formatted_voices.append({
                    "id": voice.voice_id,
                    "name": voice.name,
                    "category": voice.category,
                    "description": getattr(voice, 'description', ''),
                    "backend": "elevenlabs"
                })
            
            return formatted_voices
            
        except Exception as e:
            print(f"Error getting ElevenLabs voices: {e}")
            return []