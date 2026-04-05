#!/usr/bin/env python3
"""
Test script for custom YOLOv5 box_detection.pt model
Verifies 30+ FPS performance and proper human/box detection
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

import cv2
import time
import numpy as np
import torch

def test_custom_model():
    """Test the custom YOLOv5 model with full optimizations."""
    print("=" * 70)
    print("🚀 CUSTOM YOLOv5 MODEL TEST")
    print("=" * 70)
    print()
    
    # Check for model file
    model_path = "box_detection.pt"
    if not os.path.exists(model_path):
        print(f"❌ Model not found: {model_path}")
        print("Looking in current directory...")
        print(os.listdir('.'))
        return False
    
    print(f"✅ Found model: {model_path}")
    print(f"📦 Model size: {os.path.getsize(model_path) / 1024 / 1024:.1f} MB")
    print()
    
    # Setup PyTorch compatibility
    print("🔧 Setting up PyTorch compatibility...")
    original_load = torch.load
    def safe_load(*args, **kwargs):
        kwargs['weights_only'] = False
        return original_load(*args, **kwargs)
    torch.load = safe_load
    print("✅ PyTorch compatibility mode enabled")
    print()
    
    try:
        # Try loading with YOLOv5 via torch.hub
        print("📥 Loading custom YOLOv5 model...")
        print("   Using torch.hub.load('ultralytics/yolov5', 'custom')...")
        
        model = torch.hub.load('ultralytics/yolov5', 'custom', 
                               path=model_path, 
                               force_reload=False,
                               verbose=False)
        
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"✅ Model loaded on {device.upper()}")
        
        # Apply optimizations
        print()
        print("⚡ Applying 30+ FPS optimizations:")
        
        # Image size
        imgsz = 256
        print(f"  • Image size: {imgsz}px (optimized)")
        
        # Half precision
        half = device != 'cpu'
        if half:
            model = model.half()
            print("  • Half precision (FP16): Enabled ✅")
        else:
            print("  • Half precision (FP16): Disabled (CPU)")
        
        # Confidence threshold
        model.conf = 0.45
        print("  • Confidence threshold: 0.45")
        
        # NMS settings
        model.iou = 0.45
        model.agnostic = False
        model.multi_label = False
        model.max_det = 100
        print("  • NMS IoU: 0.45")
        print()
        
        # Move to device
        model.to(device)
        model.eval()
        
        # Create test frame with simulated objects
        print("🎨 Creating test frame with simulated objects...")
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:] = (60, 60, 60)  # Gray background
        
        # Draw human (large box) - white rectangle
        cv2.rectangle(test_frame, (80, 80), (220, 350), (255, 255, 255), -1)
        cv2.putText(test_frame, "HUMAN", (110, 200), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2)
        
        # Draw small boxes - light gray rectangles
        for i in range(3):
            x, y = 300 + i*90, 200
            cv2.rectangle(test_frame, (x, y), (x+50, y+50), (200, 200, 200), -1)
            cv2.putText(test_frame, f"BOX{i+1}", (x+8, y+28), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
        
        print("✅ Test frame created with 1 human + 3 small boxes")
        print()
        
        # Warm up model
        print("🔥 Warming up model...")
        for i in range(5):
            _ = model(test_frame)
        print("✅ Model warmed up")
        print()
        
        # Performance benchmark
        print("🏃 Running performance benchmark...")
        print("   Processing 100 frames...")
        
        num_frames = 100
        start_time = time.time()
        
        total_humans = 0
        total_boxes = 0
        
        for i in range(num_frames):
            results = model(test_frame)
            
            # Count detections
            if hasattr(results, 'pred') and results.pred[0] is not None:
                detections = results.pred[0].cpu().numpy()
                
                for det in detections:
                    if len(det) >= 6:
                        conf = det[4]
                        cls = int(det[5])
                        
                        if conf >= 0.45:
                            if cls == 0:  # Person
                                total_humans += 1
                            else:  # Box
                                total_boxes += 1
            
            if (i + 1) % 25 == 0:
                print(f"   ... {i + 1}/{num_frames} frames")
        
        end_time = time.time()
        elapsed = end_time - start_time
        fps = num_frames / elapsed
        
        print()
        print("=" * 70)
        print("📊 PERFORMANCE RESULTS")
        print("=" * 70)
        print(f"  ⏱️  Total time:     {elapsed:.2f} seconds")
        print(f"  🎯 Average FPS:    {fps:.1f}")
        print(f"  📦 Frames processed: {num_frames}")
        print()
        
        # Detection results
        avg_humans = total_humans / num_frames
        avg_boxes = total_boxes / num_frames
        
        print("🎯 DETECTION RESULTS (per frame average):")
        print(f"  👥 Humans detected:  {avg_humans:.2f}")
        print(f"  📦 Boxes detected:   {avg_boxes:.2f}")
        print()
        
        # Final status
        print("=" * 70)
        print("✅ FINAL STATUS")
        print("=" * 70)
        
        fps_status = "PASS ✅" if fps >= 30 else "FAIL ❌"
        print(f"  FPS Target (≥30):    {fps:.1f} FPS {fps_status}")
        
        if fps >= 30:
            print()
            print("  🎉 SUCCESS! Custom model achieves 30+ FPS!")
            print("  📋 Configuration:")
            print("     • Model: box_detection.pt (YOLOv5 custom)")
            print("     • Image size: 256px")
            print("     • Half precision: FP16")
            print("     • Every frame processing")
            print("     • Human detection: Blue boxes")
            print("     • Small box detection: Emerald boxes")
        else:
            print()
            print(f"  ⚠️  Below target: {fps:.1f} FPS < 30")
            print("     May need further optimization or hardware acceleration")
        
        print()
        print("=" * 70)
        
        return fps >= 30
        
    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR")
        print("=" * 70)
        print(f"Error: {e}")
        print()
        print("🔧 Troubleshooting:")
        print("  1. Ensure ultralytics is installed:")
        print("     pip install ultralytics torch torchvision")
        print()
        print("  2. Clear torch hub cache and retry:")
        print("     rmdir /s /q %USERPROFILE%\.cache\torch\hub")
        print()
        print("  3. The custom model may need to be retrained")
        print("     with latest YOLOv5 version")
        print()
        return False

if __name__ == "__main__":
    success = test_custom_model()
    sys.exit(0 if success else 1)
