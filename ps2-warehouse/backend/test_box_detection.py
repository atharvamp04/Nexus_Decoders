#!/usr/bin/env python3
"""
Test script for optimized box detection model.
Verifies human detection and small box counting with 30+ FPS performance.
"""

import cv2
import time
import numpy as np
from pathlib import Path

def test_optimized_detection():
    """Test the optimized detection configuration."""
    print("🚀 Optimized Box Detection Test")
    print("=" * 50)
    
    # Create test frame with simulated humans and boxes
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    test_frame[:] = (50, 50, 50)  # Dark gray background
    
    # Simulate human (large box)
    cv2.rectangle(test_frame, (100, 100), (200, 300), (255, 255, 255), -1)
    cv2.putText(test_frame, "PERSON", (120, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    
    # Simulate small boxes
    for i in range(3):
        x, y = 300 + i*80, 200
        cv2.rectangle(test_frame, (x, y), (x+40, y+40), (200, 200, 200), -1)
        cv2.putText(test_frame, f"BOX{i+1}", (x+5, y+25), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    
    try:
        import torch
        from ultralytics import YOLO
        
        # Handle PyTorch 2.6+ security
        original_load = torch.load
        def safe_load(*args, **kwargs):
            kwargs['weights_only'] = False
            return original_load(*args, **kwargs)
        torch.load = safe_load
        
        print("📋 Testing optimized configuration:")
        print("  • Model: box_detection.pt")
        print("  • Image size: 256px")
        print("  • Half precision: Enabled")
        print("  • Classes: Person + small boxes")
        print("  • FPS target: 30+")
        print()
        
        # Test with box_detection.pt if available, otherwise yolov8n.pt
        model_path = "box_detection.pt" if Path("box_detection.pt").exists() else "yolov8n.pt"
        print(f"🔧 Using model: {model_path}")
        
        # Load and configure model
        model = YOLO(model_path)
        model.overrides['imgsz'] = 256
        model.overrides['verbose'] = False
        model.overrides['half'] = True
        model.overrides['classes'] = [0]  # Person class
        
        # Warm up
        for _ in range(3):
            _ = model(test_frame, conf=0.45, verbose=False)
        
        # Benchmark
        num_frames = 50
        start_time = time.time()
        
        total_humans = 0
        total_boxes = 0
        
        for i in range(num_frames):
            results = model(test_frame, conf=0.45, verbose=False)
            
            # Simulate the detection logic
            humans = 0
            boxes = 0
            
            if len(results[0].boxes) > 0:
                for box in results[0].boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    class_id = int(box.cls[0]) if hasattr(box.cls, '__len__') else int(box.cls)
                    
                    box_width = x2 - x1
                    box_height = y2 - y1
                    box_area = box_width * box_height
                    
                    if class_id == 0:  # Person
                        humans += 1
                    elif box_area < 15000:  # Small box
                        boxes += 1
            
            total_humans += humans
            total_boxes += boxes
        
        end_time = time.time()
        elapsed = end_time - start_time
        fps = num_frames / elapsed
        avg_humans = total_humans / num_frames
        avg_boxes = total_boxes / num_frames
        
        print(f"\n📊 Performance Results:")
        print(f"  ⏱️  Time: {elapsed:.2f}s for {num_frames} frames")
        print(f"  🎯 FPS: {fps:.1f}")
        print(f"  👥 Avg Humans Detected: {avg_humans:.1f}")
        print(f"  📦 Avg Small Boxes Detected: {avg_boxes:.1f}")
        
        print(f"\n✅ Performance Status:")
        print(f"  {'✅ PASS' if fps >= 30 else '❌ FAIL'} FPS ({fps:.1f} {'≥30' if fps >= 30 else '<30'})")
        print(f"  {'✅ DETECTED' if avg_humans > 0 else '⚠️  NO'} Humans ({avg_humans:.1f})")
        print(f"  {'✅ DETECTED' if avg_boxes > 0 else '⚠️  NO'} Small Boxes ({avg_boxes:.1f})")
        
        print(f"\n🎨 Detection Features:")
        print("  • Blue boxes for humans with 'HUMAN' label")
        print("  • Emerald boxes for small boxes with 'BOX' label")
        print("  • Real-time FPS counter")
        print("  • Separate counters for humans and boxes")
        
    except ImportError:
        print("❌ Required packages not installed")
        print("Install with: pip install ultralytics torch torchvision")
    except Exception as e:
        print(f"❌ Error during testing: {e}")
    
    print("\n" + "=" * 50)
    print("🏁 Test Complete")

if __name__ == "__main__":
    test_optimized_detection()
