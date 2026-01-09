# -*- coding: utf-8 -*-
"""
PyInstaller runtime hook to fix Tkinter on macOS

This hook fixes the Tcl/Tk initialization issues that cause crashes
when running a bundled Tkinter app on macOS.
"""

import os
import sys


def _fix_tcl_tk_paths():
    """Set up correct paths for Tcl/Tk libraries in the app bundle."""
    if sys.platform != 'darwin':
        return
    
    # Get the app bundle's Frameworks directory
    if getattr(sys, 'frozen', False):
        # Running in a PyInstaller bundle
        bundle_dir = os.path.dirname(sys.executable)
        
        # For .app bundles, go up to Contents
        if bundle_dir.endswith('MacOS'):
            contents_dir = os.path.dirname(bundle_dir)
            frameworks_dir = os.path.join(contents_dir, 'Frameworks')
            resources_dir = os.path.join(contents_dir, 'Resources')
        else:
            frameworks_dir = bundle_dir
            resources_dir = bundle_dir
        
        # Look for Tcl/Tk in various locations
        tcl_dirs = [
            os.path.join(frameworks_dir, 'tcl'),
            os.path.join(resources_dir, 'tcl'),
            os.path.join(frameworks_dir, 'lib', 'tcl8.6'),
            os.path.join(frameworks_dir, 'lib', 'tk8.6'),
        ]
        
        tk_dirs = [
            os.path.join(frameworks_dir, 'tk'),
            os.path.join(resources_dir, 'tk'),
            os.path.join(frameworks_dir, 'lib', 'tk8.6'),
        ]
        
        # Set TCL_LIBRARY if we find a valid path
        for tcl_dir in tcl_dirs:
            if os.path.isdir(tcl_dir):
                os.environ['TCL_LIBRARY'] = tcl_dir
                break
        
        # Set TK_LIBRARY if we find a valid path
        for tk_dir in tk_dirs:
            if os.path.isdir(tk_dir):
                os.environ['TK_LIBRARY'] = tk_dir
                break


# Run the fix at import time
_fix_tcl_tk_paths()
