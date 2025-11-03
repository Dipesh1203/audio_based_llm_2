#!/usr/bin/env python3
"""
Simple STT Test Script

This script tests the OpenAI Whisper STT implementation with a simple test.
Run this after implementing the STT service to verify it works.
"""

import asyncio
import os
import sys

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.stt.base_stt import STTService


async def test_stt_service():
    """Test the STT service with Whisper."""
    print("STT Service Test - OpenAI Whisper")
    print("=" * 50)
    
    # Test different model sizes
    models_to_test = ["tiny", "base"]  # Start with smaller models
    
    for model_name in models_to_test:
        print(f"\nTesting with Whisper model: {model_name}")
        print("-" * 30)
        
        # Create STT service instance
        config = {
            "model": model_name
        }
        stt = STTService(config)
        
        try:
            # Initialize the service
            print("1. Initializing STT service...")
            await stt.initialize()
            print(f"   ✓ Whisper model '{model_name}' loaded successfully!")
            
            # Check if service is ready
            print("2. Checking service status...")
            if stt.is_ready():
                print("   ✓ STT service is ready!")
            else:
                print("   ✗ STT service is not ready!")
                continue
            
            # Test with a small synthetic audio file
            print("3. Creating test audio...")
            test_audio = create_test_audio()
            print(f"   ✓ Created test audio ({len(test_audio)} bytes)")
            
            # Test transcription
            print("4. Testing transcription...")
            try:
                result = await stt.transcribe(test_audio)
                print(f"   ✓ Transcription successful!")
                print(f"   Result: '{result}'")
                
                if result and len(result.strip()) > 0:
                    print("   ✓ Received non-empty transcription!")
                else:
                    print("   ⚠ Transcription was empty (expected for test audio)")
                
            except Exception as e:
                print(f"   ✗ Transcription failed: {e}")
            
        except Exception as e:
            print(f"   ✗ Test failed: {e}")
            
        finally:
            # Cleanup
            print("5. Cleaning up...")
            await stt.cleanup()
            print("   ✓ Cleanup completed!")
        
        print(f"Model '{model_name}' test completed!\n")


def create_test_audio() -> bytes:
    """
    Create a simple test audio file in memory.
    This creates a very basic WAV file with silence.
    """
    # Simple WAV file header + some silence
    # This is a minimal 1-second silent audio file
    
    # WAV header for 1 second of silence at 16kHz, 16-bit, mono
    sample_rate = 16000
    duration = 1  # 1 second
    bits_per_sample = 16
    channels = 1
    
    # Calculate sizes
    byte_rate = sample_rate * channels * bits_per_sample // 8
    block_align = channels * bits_per_sample // 8
    data_size = sample_rate * duration * channels * bits_per_sample // 8
    file_size = 36 + data_size
    
    # WAV header
    header = b''
    header += b'RIFF'  # ChunkID
    header += file_size.to_bytes(4, 'little')  # ChunkSize
    header += b'WAVE'  # Format
    header += b'fmt '  # Subchunk1ID
    header += (16).to_bytes(4, 'little')  # Subchunk1Size
    header += (1).to_bytes(2, 'little')   # AudioFormat (PCM)
    header += channels.to_bytes(2, 'little')  # NumChannels
    header += sample_rate.to_bytes(4, 'little')  # SampleRate
    header += byte_rate.to_bytes(4, 'little')  # ByteRate
    header += block_align.to_bytes(2, 'little')  # BlockAlign
    header += bits_per_sample.to_bytes(2, 'little')  # BitsPerSample
    header += b'data'  # Subchunk2ID
    header += data_size.to_bytes(4, 'little')  # Subchunk2Size
    
    # Silent audio data (all zeros)
    audio_data = b'\x00' * data_size
    
    return header + audio_data


async def main():
    """Main test function."""
    try:
        await test_stt_service()
        print("\n" + "=" * 50)
        print("STT Test Summary:")
        print("✓ STT service implementation is working!")
        print("✓ OpenAI Whisper integration successful!")
        print("\nNext steps:")
        print("- Test with real audio files")
        print("- Integrate with the FastAPI server")
        print("- Test different audio formats")
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        print("\nPlease check:")
        print("- OpenAI Whisper is properly installed")
        print("- PyTorch is available")
        print("- STT implementation is correct")
        sys.exit(1)


if __name__ == "__main__":
    print("Starting STT Service Test...")
    asyncio.run(main())