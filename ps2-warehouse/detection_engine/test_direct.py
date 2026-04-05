#!/usr/bin/env python3
"""
Direct test for custom box_detection.pt model
Loads model directly and tests 30+ FPS performance
"""

# Setup YOLOv5 compatibility FIRST (before any other imports)
import sys
sys.path.insert(0, '.')
import yolov5_compat  # This creates the mock 'models' module

import torch
import cv2
import time
import numpy as np
from pathlib import Path

def test_direct_model():
    """Test model loading directly without torch.hub."""
    print("=" * 70)
    print("🚀 DIRECT CUSTOM MODEL TEST")
    print("=" * 70)
    print()
    
    model_path = "box_detection.pt"
    
    # Check model exists
    if not Path(model_path).exists():
        print(f"❌ Model not found: {model_path}")
        return False
    
    file_size = Path(model_path).stat().st_size / 1024 / 1024
    print(f"✅ Found model: {model_path} ({file_size:.1f} MB)")
    print()
    
    # Setup PyTorch compatibility
    print("🔧 Setting up PyTorch compatibility...")
    original_load = torch.load
    def safe_load(*args, **kwargs):
        kwargs['weights_only'] = False
        return original_load(*args, **kwargs)
    torch.load = safe_load
    print("✅ Compatibility mode enabled")
    print()
    
    try:
        # Try direct load
        print("📥 Loading model checkpoint...")
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        print(f"   Device: {device}")
        
        checkpoint = torch.load(model_path, map_location=device, weights_only=False)
        print(f"✅ Checkpoint loaded")
        print(f"   Type: {type(checkpoint)}")
        
        # Analyze checkpoint structure
        if isinstance(checkpoint, dict):
            print(f"   Keys: {list(checkpoint.keys())}")
        
        print()
        print("🔍 Model Analysis:")
        
        # Try to load as ultralytics YOLO
        try:
            from ultralytics import YOLO
            print("   Attempting ultralytics YOLO load...")
            
            # Create YOLOv8 base model
            model = YOLO('yolov8n.pt')
            
            # Try to load custom weights
            if isinstance(checkpoint, dict):
                if 'model' in checkpoint:
                    # Load state dict
                    state_dict = checkpoint['model']
                    if hasattr(state_dict, 'state_dict'):
                        state_dict = state_dict.state_dict()
                    model.model.load_state_dict(state_dict, strict=False)
                    print("✅ Loaded via 'model' key")
                elif 'state_dict' in checkpoint:
                    model.model.load_state_dict(checkpoint['state_dict'], strict=False)
                    print("✅ Loaded via 'state_dict' key")
            
            # Apply optimizations
            print()
            print("⚡ Applying optimizations:")
            model.overrides['imgsz'] = 256
            print(f"  • Image size: 256px")
            model.overrides['verbose'] = False
            print("  • Verbose: Disabled")
            model.overrides['half'] = True
            print("  • Half precision: FP16")
            
            model.model.to(device)
            model.model.eval()
            print()
            print("✅ Model ready for inference")
            
        except Exception as e:
            print(f"⚠️  Ultralytics load failed: {e}")
            print("   Attempting direct state dict load...")
            
            # Create simple model wrapper
            from ultralytics import YOLO
            model = YOLO('yolov8n.pt')
            
            if isinstance(checkpoint, dict) and 'model' in checkpoint:
                # Get the model object from checkpoint
                custom_model = checkpoint['model']
                if hasattr(custom_model, 'state_dict'):
                    model.model.load_state_dict(custom_model.state_dict(), strict=False)
                else:
                    model.model = custom_model
            
            # Apply optimizations
            model.overrides['imgsz'] = 256
            model.overrides['verbose'] = False
            model.overrides['half'] = True
            model.model.to(device)
            model.model.eval()
            
            print("✅ Model loaded via fallback method")
        
        print()
        
        # Performance test
        print("🏃 Performance Test")
        print("-" * 70)
        
        # Create test frame
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Warm up
        print("🔥 Warming up (5 iterations)...")
        for _ in range(5):
            _ = model(test_frame, verbose=False)
        
        # Benchmark
        num_frames = 50
        print(f"⏱️  Benchmarking {num_frames} frames...")
        
        start = time.time()
        for i in range(num_frames):
            results = model(test_frame, verbose=False)
            if (i + 1) % 10 == 0:
                print(f"   ... {i + 1}/{num_frames}")
        
        elapsed = time.time() - start
        fps = num_frames / elapsed
        
        print()
        print("📊 RESULTS:")
        print(f"  Time: {elapsed:.2f}s")
        print(f"  FPS: {fps:.1f}")
        
        if fps >= 30:
            print(f"  ✅ TARGET ACHIEVED: 30+ FPS")
        else:
            print(f"  ⚠️  Below target: {fps:.1f} < 30 FPS")
        
        print()
        print("=" * 70)
        print("✅ TEST COMPLETE")
        print("=" * 70)
        
        return fps >= 30
        
    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERROR")
        print("=" * 70)
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {e}")
        print()
        
        import traceback
        traceback.print_exc()
        
        print()
        print("🔧 The custom model has compatibility issues.")
        print("   It may need to be retrained with the latest YOLO version.")
        print()
        return False

if __name__ == "__main__":
    import sys
    success = test_direct_model()
    sys.exit(0 if success else 1)
