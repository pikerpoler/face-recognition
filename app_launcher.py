#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Face Recognition App Launcher

This is the entry point for the PyInstaller-bundled app.
It handles environment setup before importing Tkinter to avoid
macOS-specific crashes with the Tk menu system.
"""

import os
import sys


def setup_environment():
    """Set up environment for bundled app on macOS."""
    if sys.platform == 'darwin':
        # Silence Tk deprecation warnings
        os.environ['TK_SILENCE_DEPRECATION'] = '1'
        
        # If running as a frozen app, set up paths
        if getattr(sys, 'frozen', False):
            # Get the app bundle directory
            bundle_dir = os.path.dirname(sys.executable)
            
            # Add the bundle directory to PATH
            os.environ['PATH'] = bundle_dir + ':' + os.environ.get('PATH', '')
            
            # Set DYLD_LIBRARY_PATH for native libraries
            frameworks_dir = os.path.join(os.path.dirname(bundle_dir), 'Frameworks')
            if os.path.isdir(frameworks_dir):
                os.environ['DYLD_LIBRARY_PATH'] = frameworks_dir


def main():
    """Main entry point."""
    # Set up environment before any tkinter imports
    setup_environment()
    
    # Now import and run the app
    # Using late import to ensure environment is set first
    from ui_customtkinter import main as run_app
    run_app()


if __name__ == '__main__':
    main()
