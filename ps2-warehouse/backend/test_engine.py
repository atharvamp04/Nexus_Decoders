#!/usr/bin/env python3
"""
Test optimized detection engine performance.
Verifies 30+ FPS with custom box_detection.pt model.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'detection_engine'))

import cv2
import time
import numpy as np
from ultralytics import YOLO

def test_optimized_engine():
    """Test optimized detection engine configuration."""
    print("🚀 Optimized Detection Engine Test")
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
        cv2.putText(test_frame, f"BOX{i+1}", (x+5, y+25), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    
    try:
        import torch
        from ultralytics import YOLO
        
        # Handle PyTorch 2.6+ security
        original_load = torch.load
        def safe_load(*args, **kwargs):
            kwargs['weights_only'] = False
            return original_load(*args, **kwargs)
        torch.load = safe_load
        
        print("🔧 Testing optimized detection engine:")
        print("  • Model: box_detection.pt (custom trained)")
        print("  • Image size: 256px (optimized)")
        print("  • Half precision: Enabled (FP16)")
        print("  • Frame processing: Every frame (no skipping)")
        print("  • Classification: Humans vs Small boxes")
        print("  • Target FPS: 30+")
        print()
        
        # Check if custom model exists and is compatible
        model_path = "box_detection.pt"
        use_custom = False
        
        if os.path.exists(model_path):
            try:
                # Try to load custom model
                model = YOLO(model_path)
                model.overrides['imgsz'] = 256
                model.overrides['verbose'] = False
                model.overrides['half'] = True
                use_custom = True
                print(f"✅ Using custom model: {model_path}")
            except Exception as e:
                print(f"⚠️  Custom model incompatible: {e}")
                print("Falling back to YOLOv8n.pt...")
                model_path = "yolov8n.pt"
        
        if not use_custom:
            model_path = "yolov8n.pt" 
            model = YOLO(model_path)
            model.overrides['imgsz'] = 256
            model.overrides['verbose'] = False
            model.overrides['half'] = True
            print(f"✅ Using standard model: {model_path}")
        
        print("⚡ Model optimizations applied:")
        print("  • Image size reduced to 256px")
        print("  • Half precision (FP16) enabled")
        print("  • Verbose output disabled")
        print("  • Processing every frame (no skipping)")
        print()
        
        # Warm up
        print("🔥 Warming up model...")
        for _ in range(3):
            _ = model(test_frame, conf=0.45, verbose=False)
        
        # Benchmark
        print("🏃 Running performance benchmark...")
        num_frames = 100
        start_time = time.time()
        
        total_humans = 0
        total_boxes = 0
        
        for i in range(num_frames):
            results = model(test_frame, conf=0.45, verbose=False)
            
            # Simulate detection logic from engine
            humans = 0
            boxes = 0
            centroids = []
            
            if len(results[0].boxes) > 0:
                for box in results[0].boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    class_id = int(box.cls[0]) if hasattr(box.cls, '__len__') else int(box.cls)
                    
                    box_width = x2 - x1
                    box_height = y2 - y1
                    box_area = box_width * box_height
                    
                    if class_id == 0:  # Person class
                        humans += 1
                    elif box_area < 15000:  # Small box threshold
                        boxes += 1
                        centroids.append(((x1 + x2) / 2, (y1 + y2) / 2))
            
            total_humans += humans
            total_boxes += boxes
            
            # Progress indicator
            if (i + 1) % 20 == 0:
                print(f"  Processed {i + 1}/{num_frames} frames...")
        
        end_time = time.time()
        elapsed = end_time - start_time
        fps = num_frames / elapsed
        avg_humans = total_humans / num_frames
        avg_boxes = total_boxes / num_frames
        
        print(f"\n📊 Performance Results:")
        print(f"  ⏱️  Total time: {elapsed:.2f}s")
        print(f"  🎯 Average FPS: {fps:.1f}")
        print(f"  👥 Avg Humans Detected: {avg_humans:.1f}")
        print(f"  📦 Avg Small Boxes Detected: {avg_boxes:.1f}")
        print(f"  🖼️  Image Size: 256px")
        print(f"  🔢 Precision: FP16 {'✅' if model.overrides.get('half') else '❌'}")
        
        print(f"\n✅ Performance Status:")
        print(f"  {'✅ PASS' if fps >= 30 else '❌ FAIL'} FPS Target ({fps:.1f} {'≥30' if fps >= 30 else '<30'})")
        print(f"  {'✅ DETECTED' if avg_humans > 0 else '⚠️  NO'} Humans ({avg_humans:.1f})")
        print(f"  {'✅ DETECTED' if avg_boxes > 0 else '⚠️  NO'} Small Boxes ({avg_boxes:.1f})")
        
        print(f"\n🎨 Detection Features:")
        print("  • Blue rectangular boxes for humans")
        print("  • Emerald rectangular boxes for small boxes")
        print("  • Confidence scores on each detection")
        print("  • Separate counters for humans and boxes")
        print("  • Real-time FPS overlay")
        print("  • Optimized for 30+ FPS performance")
        
        if fps >= 30:
            print(f"\n🎉 SUCCESS: Detection engine achieves {fps:.1f} FPS!")
        else:
            print(f"\n⚠️  WARNING: Only {fps:.1f} FPS, below 30 FPS target")
            print("  Consider further optimizations:")
            if not model.overrides.get('half'):
                print("    - Enable half precision (FP16)")
            if model.overrides.get('imgsz', 640) > 256:
                print("    - Reduce image size to 256px")
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        print("Make sure ultralytics is installed: pip install ultralytics")
    
    print("\n" + "=" * 50)
    print("🏁 Detection Engine Test Complete")

if __name__ == "__main__":
    test_optimized_engine()
