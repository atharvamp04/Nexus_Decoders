#!/usr/bin/env python3
"""
Complete test with Windows compatibility fix
Tests custom YOLOv5 model with 30+ FPS optimizations
"""

# Apply Windows compatibility patch FIRST
import sys
import os

# Fix PosixPath issue on Windows
if sys.platform == 'win32':
    import pathlib
    from pathlib import Path
    
    class PosixPath(type(Path())):
        def __new__(cls, *args, **kwargs):
            return Path(*args, **kwargs)
    
    pathlib.PosixPath = PosixPath
    print("✅ PosixPath patch applied for Windows")

# Add yolov5 to path
if os.path.exists('yolov5'):
    sys.path.insert(0, 'yolov5')
    print("✅ YOLOv5 path added")

import torch
import cv2
import time
import numpy as np
from pathlib import Path

def test_model():
    """Test custom model."""
    print("=" * 70)
    print("🚀 CUSTOM YOLOv5 MODEL TEST")
    print("=" * 70)
    print()
    
    model_path = "box_detection.pt"
    if not os.path.exists(model_path):
        print(f"❌ Model not found: {model_path}")
        return False
    
    print(f"✅ Found model: {model_path}")
    print(f"📦 Size: {os.path.getsize(model_path) / 1024 / 1024:.1f} MB")
    print()
    
    try:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"📱 Device: {device}")
        
        # Import YOLOv5 after setup
        from models.experimental import attempt_load
        from utils.general import non_max_suppression
        from utils.torch_utils import select_device
        
        print("📥 Loading model...")
        model = attempt_load(model_path, device=device)
        model.eval()
        print("✅ Model loaded")
        
        # Apply optimizations
        imgsz = 256
        half = device.type != 'cpu'
        
        if half:
            model.half()
            print("⚡ Half precision (FP16) enabled")
        
        print(f"⚡ Image size: {imgsz}px")
        print()
        
        # Create test frame
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Preprocess function
        def preprocess(frame):
            img = cv2.resize(frame, (imgsz, imgsz))
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            img = img.transpose(2, 0, 1)
            img = np.ascontiguousarray(img)
            img = torch.from_numpy(img).to(device)
            img = img.half() if half else img.float()
            img /= 255.0
            if img.ndimension() == 3:
                img = img.unsqueeze(0)
            return img
        
        # Warm up
        print("🔥 Warming up...")
        for _ in range(3):
            img = preprocess(test_frame)
            with torch.no_grad():
                _ = model(img)[0]
        
        # Benchmark
        print("🏃 Benchmarking 50 frames...")
        num_frames = 50
        start = time.time()
        
        for i in range(num_frames):
            img = preprocess(test_frame)
            with torch.no_grad():
                pred = model(img)[0]
            
            if (i + 1) % 10 == 0:
                print(f"   ... {i + 1}/{num_frames}")
        
        elapsed = time.time() - start
        fps = num_frames / elapsed
        
        print()
        print("=" * 70)
        print("📊 RESULTS")
        print("=" * 70)
        print(f"  Time: {elapsed:.2f}s for {num_frames} frames")
        print(f"  FPS: {fps:.1f}")
        
        if fps >= 30:
            print(f"  ✅ TARGET ACHIEVED: 30+ FPS")
        else:
            print(f"  ⚠️  Below target: {fps:.1f} < 30")
        
        print()
        print("🎉 Optimizations active:")
        print("  • Custom model: box_detection.pt")
        print("  • Framework: YOLOv5")
        print("  • Image size: 256px")
        print("  • Half precision: FP16")
        print("  • Frame processing: Every frame")
        print()
        
        return fps >= 30
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_model()
    sys.exit(0 if success else 1)
