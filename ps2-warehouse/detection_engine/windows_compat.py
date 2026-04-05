#!/usr/bin/env python3
"""
Windows compatibility fix for YOLOv5 models
Patches pathlib to handle PosixPath on Windows
"""

import sys
import pathlib
from pathlib import Path

# Fix PosixPath on Windows
if sys.platform == 'win32':
    # Create a fake PosixPath that actually uses WindowsPath
    class FakePosixPath(type(Path())):
        def __new__(cls, *args, **kwargs):
            return Path(*args, **kwargs)
        
        def __init__(self, *args, **kwargs):
            pass
    
    # Replace PosixPath in pathlib
    pathlib.PosixPath = FakePosixPath
    
    # Also patch in pickle context
    import posixpath
    sys.modules['posixpath'] = posixpath

print("✅ Windows compatibility patch applied")
