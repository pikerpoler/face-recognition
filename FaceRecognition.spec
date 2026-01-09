# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Face Recognition App

This creates a standalone macOS .app bundle that includes:
- Python interpreter
- All dependencies (dlib, face_recognition, customtkinter, tkinterdnd2)
- Required model files and assets

Build with: pyinstaller FaceRecognition.spec
Or use: ./build_app.sh
"""

import sys
import os
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Get the project directory
project_dir = os.path.dirname(os.path.abspath(SPEC))

# Collect data files from packages that need them
datas = []

# CustomTkinter assets (themes, images)
datas += collect_data_files('customtkinter')

# tkinterdnd2 native libraries
datas += collect_data_files('tkinterdnd2')

# face_recognition models (bundled with the package)
try:
    import face_recognition_models
    models_path = os.path.dirname(face_recognition_models.__file__)
    datas += [(models_path, 'face_recognition_models')]
except ImportError:
    print("Warning: face_recognition_models not found")

# Hidden imports - modules that PyInstaller can't detect automatically
hiddenimports = [
    # face_recognition and dlib
    'face_recognition',
    'face_recognition.api',
    'face_recognition_models',
    'dlib',
    
    # numpy (for face encodings)
    'numpy',
    'numpy.core._methods',
    'numpy.lib.format',
    
    # PIL/Pillow
    'PIL',
    'PIL.Image',
    'PIL.ImageDraw',
    
    # CustomTkinter
    'customtkinter',
    
    # tkinterdnd2
    'tkinterdnd2',
    
    # Standard library modules that might be missed
    'tkinter',
    'tkinter.filedialog',
    'tkinter.messagebox',
    'threading',
    'typing',
    're',
    'os',
    'sys',
]

# Collect all submodules for packages with complex imports
hiddenimports += collect_submodules('customtkinter')
hiddenimports += collect_submodules('PIL')

# Binary files (native libraries)
binaries = []

# Try to find tkdnd library for drag-and-drop support
try:
    import tkinterdnd2
    tkdnd_path = os.path.dirname(tkinterdnd2.__file__)
    # Look for tkdnd library in common locations
    for root, dirs, files in os.walk(tkdnd_path):
        for file in files:
            if file.endswith(('.dylib', '.so', '.dll')):
                binaries.append((os.path.join(root, file), '.'))
except ImportError:
    print("Warning: tkinterdnd2 not found")

# Analysis
a = Analysis(
    ['app_launcher.py'],
    pathex=[project_dir],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=['hooks'],  # Custom hooks directory
    hooksconfig={},
    runtime_hooks=['hooks/pyi_rth_tkinter_fix.py'],
    excludes=[
        # Exclude unnecessary modules to reduce size
        'matplotlib',
        'scipy',
        'pandas',
        'IPython',
        'jupyter',
        'notebook',
        'pytest',
        'sphinx',
        'PyQt5',
        'PyQt6',
        'PySide2',
        'PySide6',
        'wx',
    ],
    noarchive=False,
    optimize=0,
)

# Create the PYZ archive
pyz = PYZ(a.pure)

# Create the executable
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Face Recognition',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # No console window
    disable_windowed_traceback=False,
    argv_emulation=False,  # Disabled - causes Tk menu crashes on macOS
    target_arch=None,  # Build for current architecture
    codesign_identity=None,
    entitlements_file=None,
)

# Collect all files for the app bundle
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Face Recognition',
)

# Create the macOS .app bundle
app = BUNDLE(
    coll,
    name='Face Recognition.app',
    icon=None,  # Add icon path here if you have one: 'icon.icns'
    bundle_identifier='com.facerecognition.app',
    info_plist={
        'CFBundleName': 'Face Recognition',
        'CFBundleDisplayName': 'Face Recognition',
        'CFBundleVersion': '1.0.0',
        'CFBundleShortVersionString': '1.0.0',
        'NSHighResolutionCapable': True,
        'NSAppleEventsUsageDescription': 'Face Recognition needs to automate tasks.',
        'NSCameraUsageDescription': 'Face Recognition may use the camera for live recognition.',
        'LSMinimumSystemVersion': '10.13.0',
        # Fix for Tkinter menu issues on macOS
        'LSEnvironment': {
            'TK_SILENCE_DEPRECATION': '1',
        },
    },
)
