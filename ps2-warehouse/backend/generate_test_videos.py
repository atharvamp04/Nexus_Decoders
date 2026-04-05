#!/usr/bin/env python3
"""
Generate multiple test videos for different sessions
"""
import cv2
import numpy as np
import os
import sys
from pathlib import Path

# Add the backend directory to Python path
sys.path.append(str(Path(__file__).parent))

from services.video_recorder import start_recording, write_frame, stop_recording

def create_test_video(session_id, duration_seconds=5, fps=15):
    """Create a test video for a specific session"""
    print(f"Creating test video for session {session_id} ({duration_seconds}s)...")
    
    # Start recording
    video_path = start_recording(session_id, width=640, height=480, fps=fps)
    
    # Calculate number of frames
    total_frames = int(duration_seconds * fps)
    
    # Create frames
    for i in range(total_frames):
        # Create a background with gradient
        frame = np.zeros((480, 640, 3), dtype=np.uint8)
        
        # Create moving gradient based on frame
        frame[:, :] = [
            (i * 2) % 255,
            (i * 3) % 255,
            (i * 5) % 255
        ]
        
        # Add session ID and frame info
        cv2.putText(frame, f"Session {session_id}", (10, 50), 
                   cv2.FONT_HERSHEY_SIMPLEX, 1.5, (255, 255, 255), 3)
        cv2.putText(frame, f"Frame: {i+1}/{total_frames}", (10, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        # Add moving boxes to simulate detection
        num_boxes = 2 + (i % 4)
        for j in range(num_boxes):
            x = 100 + (j * 120) + (i % 30)
            y = 150 + (j * 80) + (i % 20)
            w, h = 80, 60
            
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            cv2.putText(frame, f"Box{j+1}", (x + 5, y + 35), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # Add counter overlay
        cv2.rectangle(frame, (0, 0), (210, 52), (10, 14, 26), -1)
        cv2.putText(frame, f"COUNT: {num_boxes}", (10, 36),
                   cv2.FONT_HERSHEY_SIMPLEX, 1.0, (34, 197, 94), 2)
        
        # Write frame
        success = write_frame(session_id, frame)
        if not success:
            print(f"Failed to write frame {i} for session {session_id}")
            return False
    
    # Stop recording
    final_path = stop_recording(session_id, compress=False, quality="high")
    
    # Check result
    if os.path.exists(final_path):
        size_mb = os.path.getsize(final_path) / (1024 * 1024)
        print(f"✅ Session {session_id}: {size_mb:.2f} MB, {total_frames} frames")
        return True
    else:
        print(f"❌ Session {session_id}: Failed to create video")
        return False

def main():
    """Generate test videos for multiple sessions"""
    print("=" * 60)
    print("GENERATING TEST VIDEOS")
    print("=" * 60)
    
    # Generate videos for different session IDs
    test_sessions = [
        (31, 3),   # Session 31, 3 seconds
        (32, 5),   # Session 32, 5 seconds  
        (33, 7),   # Session 33, 7 seconds
        (34, 10),  # Session 34, 10 seconds
        (35, 2),   # Session 35, 2 seconds
    ]
    
    success_count = 0
    
    for session_id, duration in test_sessions:
        if create_test_video(session_id, duration):
            success_count += 1
    
    print("\n" + "=" * 60)
    print(f"Generated {success_count}/{len(test_sessions)} test videos successfully!")
    print("\nAvailable test videos:")
    
    # List generated videos
    videos_dir = Path(__file__).parent.parent / "storage" / "videos"
    for video_file in sorted(videos_dir.glob("*.mp4")):
        size_mb = video_file.stat().st_size / (1024 * 1024)
        print(f"  Session {video_file.stem}: {size_mb:.2f} MB")
    
    print("\nAccess videos at:")
    for session_id, _ in test_sessions:
        print(f"  http://localhost:8000/api/files/video/{session_id}")
    
    print("=" * 60)

if __name__ == "__main__":
    main()
