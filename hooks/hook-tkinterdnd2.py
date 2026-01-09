# -*- coding: utf-8 -*-
"""
PyInstaller hook for tkinterdnd2

This hook ensures that tkinterdnd2's native tkdnd library is properly
bundled with the application.
"""

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, get_package_paths

# Collect all data files from tkinterdnd2 package
datas = collect_data_files('tkinterdnd2')

# Additional binary collection for tkdnd native library
hiddenimports = ['tkinterdnd2']

try:
    import tkinterdnd2
    pkg_path = os.path.dirname(tkinterdnd2.__file__)
    
    # Look for tkdnd directory containing native libraries
    tkdnd_dir = os.path.join(pkg_path, 'tkdnd')
    if os.path.exists(tkdnd_dir):
        # Add the entire tkdnd directory
        for root, dirs, files in os.walk(tkdnd_dir):
            for file in files:
                src = os.path.join(root, file)
                # Calculate relative destination
                rel_path = os.path.relpath(root, pkg_path)
                dst = os.path.join('tkinterdnd2', rel_path)
                datas.append((src, dst))
                
except ImportError:
    pass
