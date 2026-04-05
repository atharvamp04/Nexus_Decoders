#!/usr/bin/env python3
"""
Test script to verify video recording functionality
"""
import cv2
import numpy as np
import os
import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.append(str(Path(__file__).parent))

from services.video_recorder import start_recording, write_frame, stop_recording

def test_video_recording():
    """Test video recording with synthetic frames"""
    print("Testing video recording system...")
    
    # Test session ID
    test_session_id = 9999
    
    # Start recording
    print("1. Starting video recording...")
    video_path = start_recording(test_session_id, width=640, height=480, fps=15.0)
    print(f"   Video path: {video_path}")
    
    # Check if file was created
    if os.path.exists(video_path):
        initial_size = os.path.getsize(video_path)
        print(f"   Initial file size: {initial_size} bytes")
    else:
        print("   ERROR: Video file not created!")
        return False
    
    # Create and write test frames
    print("2. Writing test frames...")
    for i in range(100):  # Write 100 frames
        # Create a test frame (color gradient that changes)
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:, :] = [i % 255, (i*2) % 255, (i*3) % 255]
        
        # Add some text
        cv2.putText(frame, f"Frame {i}", (50, 240), cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
        
        success = write_frame(test_session_id, frame)
        if not success:
            print(f"   ERROR: Failed to write frame {i}")
            return False
    
    print("   100 frames written successfully")
    
    # Check file size during recording
    if os.path.exists(video_path):
        mid_size = os.path.getsize(video_path)
        print(f"   File size during recording: {mid_size} bytes")
    
    # Stop recording
    print("3. Stopping video recording...")
    final_path = stop_recording(test_session_id, compress=False, quality="medium")
    print(f"   Final video path: {final_path}")
    
    # Check final file
    if os.path.exists(final_path):
        final_size = os.path.getsize(final_path)
        print(f"   Final file size: {final_size} bytes")
        
        if final_size < 1024:
            print("   ERROR: Video file is too small!")
            return False
        
        # Try to open and validate the video
        print("4. Validating video file...")
        cap = cv2.VideoCapture(final_path)
        if not cap.isOpened():
            print("   ERROR: Cannot open video file!")
            return False
        
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"   Video info: {frame_count} frames, {fps:.2f}fps, {width}x{height}")
        
        cap.release()
        
        if frame_count == 0:
            print("   ERROR: Video has no frames!")
            return False
        
        print("   ✅ Video recording test PASSED!")
        return True
    else:
        print("   ERROR: Final video file not found!")
        return False

def test_codecs():
    """Test different video codecs"""
    print("\nTesting different codecs...")
    
    codecs_to_test = [
        ("H264", cv2.VideoWriter_fourcc(*"H264")),
        ("XVID", cv2.VideoWriter_fourcc(*"XVID")),
        ("MJPG", cv2.VideoWriter_fourcc(*"MJPG")),
        ("MP4V", cv2.VideoWriter_fourcc(*"MP4V")),
        ("DIVX", cv2.VideoWriter_fourcc(*"DIVX")),
    ]
    
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    test_frame[:] = (100, 150, 200)
    
    for codec_name, fourcc in codecs_to_test:
        test_path = f"test_{codec_name.lower()}.mp4"
        
        try:
            writer = cv2.VideoWriter(test_path, fourcc, 15.0, (640, 480))
            if writer.isOpened():
                # Write a few frames
                for i in range(10):
                    frame = test_frame.copy()
                    frame[:, :] = [(i*25) % 255, ((i*25)+100) % 255, ((i*25)+200) % 255]
                    writer.write(frame)
                
                writer.release()
                
                if os.path.exists(test_path):
                    size = os.path.getsize(test_path)
                    print(f"   {codec_name}: ✅ {size} bytes")
                    
                    # Test if we can read it back
                    cap = cv2.VideoCapture(test_path)
                    if cap.isOpened():
                        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                        print(f"      Readable: {frames} frames")
                        cap.release()
                    else:
                        print(f"      ❌ Not readable")
                    
                    os.remove(test_path)
                else:
                    print(f"   {codec_name}: ❌ No file created")
            else:
                print(f"   {codec_name}: ❌ Writer not opened")
                if writer:
                    writer.release()
        except Exception as e:
            print(f"   {codec_name}: ❌ Error: {e}")

if __name__ == "__main__":
    print("=" * 60)
    print("VIDEO RECORDING SYSTEM TEST")
    print("=" * 60)
    
    # Test codecs first
    test_codecs()
    
    # Test full recording system
    success = test_video_recording()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ ALL TESTS PASSED - Video recording is working!")
    else:
        print("❌ TESTS FAILED - Video recording has issues!")
    print("=" * 60)
