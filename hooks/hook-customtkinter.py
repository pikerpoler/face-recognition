# -*- coding: utf-8 -*-
"""
PyInstaller hook for customtkinter

This hook ensures that customtkinter's themes and assets are properly
bundled with the application.
"""

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

# Collect all data files (themes, assets, JSON configs)
datas = collect_data_files('customtkinter')

# Collect all submodules
hiddenimports = collect_submodules('customtkinter')
