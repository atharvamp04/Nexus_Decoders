#!/usr/bin/env python3
"""
YOLOv5 Compatibility Module
Creates mock 'models' module for loading custom box_detection.pt
"""

import sys
import types

# Create mock 'models' module structure that YOLOv5 expects
if 'models' not in sys.modules:
    models_module = types.ModuleType('models')
    models_module.__path__ = []
    sys.modules['models'] = models_module
    
    # Create submodules
    sys.modules['models.yolo'] = types.ModuleType('models.yolo')
    sys.modules['models.common'] = types.ModuleType('models.common')

print("✅ YOLOv5 compatibility modules created")
