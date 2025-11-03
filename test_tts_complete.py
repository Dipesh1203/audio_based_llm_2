#!/usr/bin/env python3
"""
TTS Service Test Script

This script tests the Text-to-Speech implementation with both Edge TTS (free)
and ElevenLabs (premium) backends. Run this to verify TTS functionality.
"""

import asyncio
import os
import sys
from pathlib import Path

# Add the src directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.tts.base_tts import TTSService


async def test_tts_service():
    """Test TTS service with different backends and configurations."""
    print("TTS Service Test - Edge TTS & ElevenLabs")
    print("=" * 60)
    
    # Test messages
    test_messages = [
        "Hello! This is a test of the text-to-speech system.",
        "The quick brown fox jumps over the lazy dog.",
        "Welcome to our customer support service. How can I help you today?"
    ]
    
    # Test configurations
    test_configs = [
        {
            "name": "Edge TTS (Free)",
            "config": {
                "backend": "edge",
                "voice": "en-US-AriaNeural"
            },
            "required": True  # Always test this
        },
        {
            "name": "Edge TTS (Male Voice)",
            "config": {
                "backend": "edge", 
                "voice": "en-US-DavisNeural"
            },
            "required": False
        },
        {
            "name": "ElevenLabs (Premium)",
            "config": {
                "backend": "elevenlabs",
                "voice_id": "21m00Tcm4TlvDq8ikWAM",  # Rachel voice
                "model": "eleven_turbo_v2_5"
            },
            "required": False  # Only if API key available
        }
    ]
    
    results = []
    
    for test_case in test_configs:
        print(f"\n{'-' * 60}")
        print(f"Testing: {test_case['name']}")
        print(f"Config: {test_case['config']}")
        print(f"{'-' * 60}")
        
        tts = TTSService(test_case["config"])
        test_result = {
            "name": test_case["name"],
            "config": test_case["config"],
            "success": False,
            "error": None,
            "audio_files": []
        }
        
        try:
            # 1. Test initialization
            print("1. Initializing TTS service...")
            await tts.initialize()
            print(f"   ✓ {test_case['name']} initialized successfully!")
            
            # 2. Check service status
            print("2. Checking service status...")
            if tts.is_ready():
                print("   ✓ TTS service is ready!")
            else:
                print("   ✗ TTS service is not ready!")
                continue
            
            # 3. Test voice listing (if supported)
            print("3. Testing voice listing...")
            try:
                voices = await tts.get_available_voices()
                if voices:
                    print(f"   ✓ Found {len(voices)} available voices")
                    # Show first 3 voices
                    for i, voice in enumerate(voices[:3]):
                        print(f"     - {voice.get('name', voice.get('id', 'Unknown'))}")
                else:
                    print("   - No voices returned (may not be supported)")
            except Exception as e:
                print(f"   - Voice listing failed: {e}")
            
            # 4. Test synthesis
            print("4. Testing text-to-speech synthesis...")
            test_text = test_messages[0]  # Use first test message
            
            audio_data = await tts.synthesize(test_text)
            
            if audio_data and len(audio_data) > 0:
                print(f"   ✓ Synthesis successful! Generated {len(audio_data)} bytes of audio")
                
                # Save audio file for manual testing
                output_dir = Path("test_output")
                output_dir.mkdir(exist_ok=True)
                
                backend_name = test_case["config"]["backend"]
                voice_name = test_case["config"].get("voice", "default").replace(":", "_")
                filename = f"tts_test_{backend_name}_{voice_name}.mp3"
                filepath = output_dir / filename
                
                with open(filepath, "wb") as f:
                    f.write(audio_data)
                
                print(f"   ✓ Audio saved to: {filepath}")
                test_result["audio_files"].append(str(filepath))
                
            else:
                print("   ✗ Synthesis returned empty audio!")
                continue
            
            # 5. Test streaming (if different from regular synthesis)
            print("5. Testing streaming synthesis...")
            try:
                stream_buffer = await tts.synthesize_stream(test_text)
                stream_data = stream_buffer.read()
                
                if stream_data and len(stream_data) > 0:
                    print(f"   ✓ Streaming synthesis successful! {len(stream_data)} bytes")
                else:
                    print("   - Streaming returned empty data")
                    
            except Exception as e:
                print(f"   - Streaming synthesis failed: {e}")
            
            # Mark as successful
            test_result["success"] = True
            print(f"   ✓ All tests passed for {test_case['name']}!")
            
        except Exception as e:
            test_result["error"] = str(e)
            error_msg = str(e)
            
            # Handle specific error cases
            if "api_key" in error_msg.lower() or "elevenlabs" in error_msg.lower():
                if not test_case["required"]:
                    print(f"   - Skipped {test_case['name']}: {error_msg}")
                    print("   - This is optional. Set ELEVENLABS_API_KEY to test.")
                else:
                    print(f"   ✗ {test_case['name']} failed: {error_msg}")
            else:
                print(f"   ✗ {test_case['name']} failed: {error_msg}")
        
        finally:
            # 6. Test cleanup
            print("6. Cleaning up...")
            await tts.cleanup()
            print("   ✓ Cleanup completed!")
            
        results.append(test_result)
        print(f"\n{test_case['name']} test completed!")
    
    # Print summary
    print("\n" + "=" * 60)
    print("TTS Test Summary")
    print("=" * 60)
    
    successful_tests = [r for r in results if r["success"]]
    failed_tests = [r for r in results if not r["success"]]
    
    print(f"✓ Successful tests: {len(successful_tests)}")
    print(f"✗ Failed tests: {len(failed_tests)}")
    
    if successful_tests:
        print("\n✓ Working TTS backends:")
        for result in successful_tests:
            print(f"  - {result['name']}")
            if result["audio_files"]:
                print(f"    Audio: {result['audio_files'][0]}")
    
    if failed_tests:
        print("\n✗ Failed TTS backends:")
        for result in failed_tests:
            print(f"  - {result['name']}: {result['error']}")
    
    # Final recommendations
    print("\n" + "=" * 60)
    print("Recommendations:")
    print("=" * 60)
    
    if any(r["name"].startswith("Edge TTS") and r["success"] for r in results):
        print("✓ Edge TTS is working - you have free TTS available!")
        print("  - No API key required")
        print("  - Good quality Microsoft voices")
        print("  - Ready for production use")
    
    if any(r["name"].startswith("ElevenLabs") and r["success"] for r in results):
        print("✓ ElevenLabs is working - premium quality TTS available!")
        print("  - High-quality natural voices")
        print("  - Multiple voice options")
        print("  - Suitable for professional applications")
    
    if not successful_tests:
        print("✗ No TTS backends are working!")
        print("  - Check your installation: pip install edge-tts elevenlabs")
        print("  - For ElevenLabs: set ELEVENLABS_API_KEY environment variable")
    
    print("\nNext steps:")
    print("- Test audio files in test_output/ directory")
    print("- Integrate TTS with your application")
    print("- Configure preferred TTS backend in your app config")


async def main():
    """Main test function."""
    try:
        await test_tts_service()
        
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        print("\nPlease check:")
        print("- TTS dependencies are installed: pip install edge-tts elevenlabs")
        print("- Network connection for downloading voices")
        print("- TTS implementation is correct")
        sys.exit(1)


if __name__ == "__main__":
    print("Starting TTS Service Test...")
    print("This will test both free (Edge TTS) and premium (ElevenLabs) options.\n")
    asyncio.run(main())