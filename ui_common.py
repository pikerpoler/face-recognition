# -*- coding: utf-8 -*-
"""
Common UI Utilities

Shared utilities for all UI implementations including validation,
progress callbacks, and result formatting.
"""

import os
import re
from typing import Callable, Optional, List, Dict, Any, Protocol


# Image file extensions regex pattern
IMAGE_EXTENSIONS_PATTERN = re.compile(r'.*\.(jpg|jpeg|png)', flags=re.I)


class ProgressCallback(Protocol):
    """Protocol for progress callback functions."""
    def __call__(self, current: int, total: int, filename: str) -> None:
        """
        Called when progress is updated.
        
        Args:
            current: Current item number (1-indexed)
            total: Total number of items
            filename: Name of the file currently being processed
        """
        ...


def get_image_files(folder_path: str) -> List[str]:
    """
    Get all image files from a folder.
    
    Args:
        folder_path: Path to folder containing images
        
    Returns:
        List of full paths to image files
    """
    if not os.path.isdir(folder_path):
        return []
    
    return [
        os.path.join(folder_path, f) 
        for f in os.listdir(folder_path) 
        if IMAGE_EXTENSIONS_PATTERN.match(f)
    ]


def validate_folder(folder_path: str, folder_name: str = "Folder") -> tuple[bool, str]:
    """
    Validate a single folder path.
    
    Args:
        folder_path: Path to validate
        folder_name: Name to use in error messages
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not folder_path:
        return False, f"{folder_name} path is required."
    
    if not os.path.exists(folder_path):
        return False, f"{folder_name} does not exist: {folder_path}"
    
    if not os.path.isdir(folder_path):
        return False, f"{folder_name} is not a directory: {folder_path}"
    
    return True, ""


def validate_folders(
    known_folder: str, 
    unknown_folder: str, 
    output_folder: str
) -> tuple[bool, List[str]]:
    """
    Validate all three folder paths.
    
    Args:
        known_folder: Path to folder with known people images
        unknown_folder: Path to folder with unknown images
        output_folder: Path to output folder
        
    Returns:
        tuple: (all_valid, list_of_errors)
    """
    errors = []
    
    # Validate known people folder
    valid, error = validate_folder(known_folder, "Known people folder")
    if not valid:
        errors.append(error)
    elif not get_image_files(known_folder):
        errors.append(f"Known people folder contains no image files: {known_folder}")
    
    # Validate unknown images folder
    valid, error = validate_folder(unknown_folder, "Unknown images folder")
    if not valid:
        errors.append(error)
    elif not get_image_files(unknown_folder):
        errors.append(f"Unknown images folder contains no image files: {unknown_folder}")
    
    # Validate output folder (can be created)
    if not output_folder:
        errors.append("Output folder path is required.")
    else:
        parent_dir = os.path.dirname(output_folder)
        if parent_dir and not os.path.exists(parent_dir):
            errors.append(f"Parent directory of output folder does not exist: {parent_dir}")
    
    return len(errors) == 0, errors


def format_result_line(
    filename: str, 
    name: str, 
    distance: Optional[float] = None, 
    show_distance: bool = False
) -> str:
    """
    Format a single result line (CSV-style).
    
    Args:
        filename: Name of the processed file
        name: Identified person name or status
        distance: Face distance value (if available)
        show_distance: Whether to include distance in output
        
    Returns:
        Formatted string
    """
    if show_distance and distance is not None:
        return f"{filename},{name},{distance:.4f}"
    return f"{filename},{name}"


def format_results(
    results: List[Dict[str, Any]], 
    show_distance: bool = False
) -> str:
    """
    Format all results as CSV-style output.
    
    Args:
        results: List of result dictionaries from FaceRecognitionService
        show_distance: Whether to include distance values
        
    Returns:
        Formatted string with newlines
    """
    lines = []
    
    for result in results:
        filename = os.path.basename(result.get('file', 'unknown'))
        faces = result.get('faces', [])
        
        if not faces:
            lines.append(format_result_line(filename, "no_persons_found", show_distance=show_distance))
        else:
            for face in faces:
                name = face.get('name', 'Unknown')
                distance = face.get('distance')
                lines.append(format_result_line(filename, name, distance, show_distance))
    
    return "\n".join(lines)


def format_warnings(warnings: List[str]) -> str:
    """
    Format warnings for display.
    
    Args:
        warnings: List of warning messages
        
    Returns:
        Formatted string with newlines
    """
    if not warnings:
        return ""
    return "Warnings:\n" + "\n".join(f"  - {w}" for w in warnings)


def ensure_output_folder(output_folder: str) -> bool:
    """
    Ensure output folder exists, creating it if necessary.
    
    Args:
        output_folder: Path to output folder
        
    Returns:
        True if folder exists or was created, False on error
    """
    try:
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        return True
    except OSError:
        return False
