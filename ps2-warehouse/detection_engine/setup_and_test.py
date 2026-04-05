#!/usr/bin/env python3
"""
Complete YOLOv5 Setup and Test Script
Installs YOLOv5 and tests custom model with 30+ FPS
"""

import subprocess
import sys
import os

def setup_yolov5():
    """Install YOLOv5 requirements."""
    print("=" * 70)
    print("🔧 YOLOv5 Setup")
    print("=" * 70)
    print()
    
    # Check if YOLOv5 is already available
    try:
        import models.yolo
        print("✅ YOLOv5 modules already available")
        return True
    except ImportError:
        print("📥 YOLOv5 not found, setting up...")
    
    # Clone YOLOv5 if not present
    yolov5_dir = "yolov5"
    if not os.path.exists(yolov5_dir):
        print("📥 Cloning YOLOv5 repository...")
        try:
            subprocess.run([
                "git", "clone", "--depth", "1", 
                "https://github.com/ultralytics/yolov5.git", 
                yolov5_dir
            ], check=True, capture_output=True)
            print("✅ YOLOv5 cloned successfully")
        except:
            print("⚠️  Git clone failed, trying alternative method...")
            return False
    else:
        print("✅ YOLOv5 directory already exists")
    
    # Install YOLOv5 requirements
    print("📦 Installing YOLOv5 requirements...")
    req_file = os.path.join(yolov5_dir, "requirements.txt")
    if os.path.exists(req_file):
        try:
            subprocess.run([
                sys.executable, "-m", "pip", "install", "-r", req_file
            ], check=True, capture_output=True)
            print("✅ YOLOv5 requirements installed")
        except Exception as e:
            print(f"⚠️  Failed to install requirements: {e}")
            return False
    
    # Add yolov5 to Python path
    if yolov5_dir not in sys.path:
        sys.path.insert(0, yolov5_dir)
        print(f"✅ Added {yolov5_dir} to Python path")
    
    return True

def test_custom_model():
    """Test the custom model."""
    print()
    print("=" * 70)
    print("🚀 CUSTOM MODEL TEST")
    print("=" * 70)
    print()
    
    model_path = "box_detection.pt"
    if not os.path.exists(model_path):
        print(f"❌ Model not found: {model_path}")
        return False
    
    try:
        import torch
        import cv2
        import time
        import numpy as np
        
        # Setup device
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"📱 Device: {device}")
        
        # Load model using YOLOv5
        print(f"📥 Loading custom model: {model_path}")
        
        # Import YOLOv5 after setup
        sys.path.insert(0, 'yolov5')
        from models.experimental import attempt_load
        
        # Load model
        model = attempt_load(model_path, device=device)
        model.eval()
        
        # Apply optimizations
        imgsz = 256
        half = device.type != 'cpu'
        
        if half:
            model.half()
        
        print(f"✅ Model loaded")
        print(f"   Image size: {imgsz}px")
        print(f"   Half precision: {half}")
        print()
        
        # Create test frame
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Warm up
        print("🔥 Warming up...")
        for _ in range(3):
            img = torch.from_numpy(test_frame).to(device)
            img = img.half() if half else img.float()
            img /= 255.0
            if img.ndimension() == 3:
                img = img.unsqueeze(0)
            
            with torch.no_grad():
                _ = model(img)
        
        # Benchmark
        print("🏃 Benchmarking...")
        num_frames = 30
        start = time.time()
        
        for i in range(num_frames):
            img = torch.from_numpy(test_frame).to(device)
            img = img.half() if half else img.float()
            img /= 255.0
            if img.ndimension() == 3:
                img = img.unsqueeze(0)
            
            with torch.no_grad():
                _ = model(img)
            
            if (i + 1) % 10 == 0:
                print(f"   ... {i + 1}/{num_frames}")
        
        elapsed = time.time() - start
        fps = num_frames / elapsed
        
        print()
        print("📊 RESULTS:")
        print(f"   Frames: {num_frames}")
        print(f"   Time: {elapsed:.2f}s")
        print(f"   FPS: {fps:.1f}")
        
        if fps >= 30:
            print(f"   ✅ TARGET ACHIEVED: 30+ FPS")
        else:
            print(f"   ⚠️  Below target: {fps:.1f} < 30")
        
        return fps >= 30
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main setup and test."""
    print("\n" + "=" * 70)
    print("YOLOv5 CUSTOM MODEL SETUP & TEST")
    print("=" * 70 + "\n")
    
    # Setup YOLOv5
    if not setup_yolov5():
        print("\n❌ Setup failed")
        print("\n🔧 Manual setup required:")
        print("   1. git clone https://github.com/ultralytics/yolov5.git")
        print("   2. cd yolov5")
        print("   3. pip install -r requirements.txt")
        return 1
    
    # Test model
    success = test_custom_model()
    
    print()
    print("=" * 70)
    if success:
        print("✅ SETUP & TEST COMPLETE - 30+ FPS ACHIEVED")
    else:
        print("⚠️  TEST COMPLETE - See results above")
    print("=" * 70)
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
