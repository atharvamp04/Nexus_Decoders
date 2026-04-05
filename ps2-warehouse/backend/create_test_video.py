#!/usr/bin/env python3
"""
Create a test video for playback testing
"""
import cv2
import numpy as np
import os
import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.append(str(Path(__file__).parent))

from services.video_recorder import start_recording, write_frame, stop_recording

def create_test_video():
    """Create a test video that simulates a real detection session"""
    print("Creating test video for playback testing...")
    
    # Use session ID 40 (next available)
    test_session_id = 40
    
    # Start recording
    print(f"Starting recording for session {test_session_id}...")
    video_path = start_recording(test_session_id, width=640, height=480, fps=15.0)
    
    # Create frames that simulate box detection
    print("Creating detection simulation frames...")
    for i in range(150):  # 150 frames = 10 seconds at 15fps
        # Create a background
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        frame[:] = (50, 50, 80)  # Dark blue background
        
        # Simulate detected boxes
        num_boxes = 3 + (i % 5)  # 3-7 boxes
        for j in range(num_boxes):
            # Random box positions that move slightly
            x = 100 + (j * 80) + (i % 20)
            y = 100 + (j * 60) + (i % 15)
            w = 60
            h = 40
            
            # Draw box
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            
            # Add box number
            cv2.putText(frame, f"Box{j+1}", (x + 5, y + 25), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Add counter overlay (like in real detection)
        cv2.rectangle(frame, (0, 0), (210, 52), (10, 14, 26), -1)
        cv2.putText(frame, f"COUNT: {num_boxes}", (10, 36),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (34, 197, 94), 2)
        
        # Add frame info
        cv2.putText(frame, f"Frame: {i}", (10, 460),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Write frame
        success = write_frame(test_session_id, frame)
        if not success:
            print(f"Failed to write frame {i}")
            return False
    
    # Stop recording
    print("Stopping recording...")
    final_path = stop_recording(test_session_id, compress=False, quality="high")
    
    # Check result
    if os.path.exists(final_path):
        size_mb = os.path.getsize(final_path) / (1024 * 1024)
        print(f"✅ Test video created: {final_path}")
        print(f"   Size: {size_mb:.2f} MB")
        
        # Validate
        cap = cv2.VideoCapture(final_path)
        if cap.isOpened():
            frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            cap.release()
            
            print(f"   Video: {frames} frames, {fps:.2f}fps, {width}x{height}")
            print(f"   Duration: {frames/fps:.1f} seconds")
            
            if frames > 0:
                print("✅ Test video is ready for playback!")
                print(f"   Access it at: http://localhost:8000/api/files/video/{test_session_id}")
                return True
            else:
                print("❌ Video has no frames")
                return False
        else:
            print("❌ Cannot open video file")
            return False
    else:
        print("❌ Video file not created")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("CREATING TEST VIDEO FOR PLAYBACK")
    print("=" * 60)
    
    success = create_test_video()
    
    print("\n" + "=" * 60)
    if success:
        print("✅ TEST VIDEO CREATED SUCCESSFULLY!")
        print("Now you can test video playback in the browser.")
    else:
        print("❌ FAILED TO CREATE TEST VIDEO")
    print("=" * 60)
