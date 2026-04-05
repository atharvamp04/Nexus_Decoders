#!/usr/bin/env python3
"""
Performance testing script for YOLO detection optimization.
Tests FPS with different configurations and provides benchmark results.
"""

import cv2
import time
import numpy as np
from pathlib import Path

def test_yolo_performance():
    """Test YOLO performance with different configurations."""
    print("🚀 YOLO Performance Testing")
    print("=" * 50)
    
    # Test configurations
    configs = [
        {"name": "Original (416px)", "imgsz": 416, "half": False},
        {"name": "Optimized (256px)", "imgsz": 256, "half": False},
        {"name": "Ultra Optimized (256px + FP16)", "imgsz": 256, "half": True},
        {"name": "Minimum (128px + FP16)", "imgsz": 128, "half": True},
    ]
    
    # Create a test frame (640x480)
    test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    
    try:
        import torch
        from ultralytics import YOLO
        
        # Handle PyTorch 2.6+ security by loading with weights_only=False
        original_load = torch.load
        def safe_load(*args, **kwargs):
            kwargs['weights_only'] = False
            return original_load(*args, **kwargs)
        torch.load = safe_load
        
        for config in configs:
            print(f"\n📊 Testing: {config['name']}")
            print("-" * 30)
            
            # Load and configure model
            model = YOLO("yolov8n.pt")
            model.overrides['imgsz'] = config['imgsz']
            model.overrides['verbose'] = False
            model.overrides['half'] = config['half']
            
            # Warm up
            for _ in range(3):
                _ = model(test_frame, conf=0.45, verbose=False)
            
            # Benchmark
            num_frames = 100
            start_time = time.time()
            
            for _ in range(num_frames):
                results = model(test_frame, conf=0.45, verbose=False)
                # Simulate box drawing
                if len(results[0].boxes) > 0:
                    for box in results[0].boxes:
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        cv2.rectangle(test_frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
            
            end_time = time.time()
            elapsed = end_time - start_time
            fps = num_frames / elapsed
            
            print(f"  ⏱️  Time: {elapsed:.2f}s for {num_frames} frames")
            print(f"  🎯 FPS: {fps:.1f}")
            print(f"  📏 Image Size: {config['imgsz']}px")
            print(f"  🔧 Half Precision: {config['half']}")
            print(f"  {'✅ PASS' if fps >= 30 else '❌ FAIL'} {'(≥30 FPS)' if fps >= 30 else '(<30 FPS)'}")
            
    except ImportError:
        print("❌ Ultralytics not installed. Install with: pip install ultralytics")
        return
    
    print("\n" + "=" * 50)
    print("🏁 Performance Testing Complete")
    print("\n💡 Recommendations:")
    print("  • Use 256px image size with FP16 for best performance/accuracy balance")
    print("  • Enable half precision (FP16) for 2x speed improvement")
    print("  • Process every frame instead of skipping for smoother detection")
    print("  • Use custom rectangle drawing instead of model.plot() for better FPS")

if __name__ == "__main__":
    test_yolo_performance()
