# -*- coding: utf-8 -*-
"""
Face Recognition Service - Inner API Layer

This module provides the service layer that wraps the core API and handles
file I/O, folder management, and progress reporting.
"""

import os
from typing import Callable, Optional, List, Dict, Any
from PIL import Image
import threading

from face_recognition_api import scan_known_people, process_image
from ui_common import get_image_files, ensure_output_folder, validate_folders


class FaceRecognitionService:
    """
    Service class that provides high-level face recognition operations.
    Handles folder-based processing with progress callbacks.
    """
    
    def __init__(self, warning_callback: Optional[Callable[[str], None]] = None):
        """
        Initialize the service.
        
        Args:
            warning_callback: Optional callback for warning messages
        """
        self.warning_callback = warning_callback
        self._known_names: List[str] = []
        self._known_encodings: List[Any] = []
        self._scan_warnings: List[str] = []
        self._stop_flag = False
        self._stop_lock = threading.Lock()
    
    def stop_processing(self):
        """Stop the current processing operation."""
        with self._stop_lock:
            self._stop_flag = True
    
    def reset_stop_flag(self):
        """Reset the stop flag for a new processing operation."""
        with self._stop_lock:
            self._stop_flag = False
    
    def load_known_people(self, known_people_folder: str) -> tuple[int, List[str]]:
        """
        Load and encode faces from the known people folder.
        
        Args:
            known_people_folder: Path to folder containing images of known people
            
        Returns:
            tuple: (number_of_people_loaded, list_of_warnings)
        """
        image_files = get_image_files(known_people_folder)
        
        # Load images with names (filename without extension)
        images_with_names = []
        for file_path in image_files:
            basename = os.path.splitext(os.path.basename(file_path))[0]
            try:
                img = Image.open(file_path)
                # Convert to RGB if necessary (handles RGBA, grayscale, etc.)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                images_with_names.append((basename, img))
            except Exception as e:
                warning = f"Could not load image {file_path}: {e}"
                self._scan_warnings.append(warning)
                if self.warning_callback:
                    self.warning_callback(warning)
        
        # Scan all known people
        self._known_names, self._known_encodings, warnings = scan_known_people(
            images_with_names,
            warning_callback=self.warning_callback
        )
        
        self._scan_warnings.extend(warnings)
        
        return len(self._known_names), self._scan_warnings
    
    def process_folders(
        self,
        known_people_folder: str,
        unknown_people_folder: str,
        output_folder: str,
        tolerance: float = 0.6,
        show_distance: bool = False,
        progress_callback: Optional[Callable[[int, int, str], None]] = None
    ) -> Dict[str, Any]:
        """
        Process all images in the unknown folder against known people.
        
        Args:
            known_people_folder: Path to folder with known people images
            unknown_people_folder: Path to folder with unknown images to process
            output_folder: Path to save annotated output images
            tolerance: Face distance threshold (lower = stricter matching)
            show_distance: Whether to include distance in results
            progress_callback: Optional callback(current, total, filename) for progress updates
            
        Returns:
            dict: {
                'results': [{'file': str, 'faces': [...], 'warnings': [...]}],
                'total_processed': int,
                'total_faces_found': int,
                'total_matches': int,
                'warnings': [str],
                'success': bool,
                'error': str or None
            }
        """
        # Validate folders
        valid, errors = validate_folders(known_people_folder, unknown_people_folder, output_folder)
        if not valid:
            return {
                'results': [],
                'total_processed': 0,
                'total_faces_found': 0,
                'total_matches': 0,
                'warnings': errors,
                'success': False,
                'error': "; ".join(errors)
            }
        
        # Ensure output folder exists
        if not ensure_output_folder(output_folder):
            return {
                'results': [],
                'total_processed': 0,
                'total_faces_found': 0,
                'total_matches': 0,
                'warnings': [],
                'success': False,
                'error': f"Could not create output folder: {output_folder}"
            }
        
        # Reset stop flag at start of processing
        self.reset_stop_flag()
        
        # Load known people
        num_known, scan_warnings = self.load_known_people(known_people_folder)
        
        # Check for stop after loading known people
        with self._stop_lock:
            should_stop = self._stop_flag
        if should_stop:
            return {
                'results': [],
                'total_processed': 0,
                'total_faces_found': 0,
                'total_matches': 0,
                'warnings': scan_warnings,
                'success': False,
                'error': 'Processing stopped by user',
                'stopped': True
            }
        
        if num_known == 0:
            return {
                'results': [],
                'total_processed': 0,
                'total_faces_found': 0,
                'total_matches': 0,
                'warnings': scan_warnings,
                'success': False,
                'error': "No faces found in known people folder"
            }
        
        # Get unknown images to process
        unknown_files = get_image_files(unknown_people_folder)
        total_files = len(unknown_files)
        
        results = []
        all_warnings = list(scan_warnings)
        total_faces = 0
        total_matches = 0
        
        # Process each unknown image
        for i, file_path in enumerate(unknown_files):
            # Check for stop flag
            with self._stop_lock:
                should_stop = self._stop_flag
            if should_stop:
                return {
                    'results': results,
                    'total_processed': i,
                    'total_faces_found': total_faces,
                    'total_matches': total_matches,
                    'warnings': all_warnings,
                    'success': False,
                    'error': 'Processing stopped by user',
                    'stopped': True
                }
            
            filename = os.path.basename(file_path)
            
            # Report progress
            if progress_callback:
                progress_callback(i + 1, total_files, filename)
            
            try:
                # Load image
                img = Image.open(file_path)
                if img.mode != 'RGB':
                    img = img.convert('RGB')
                
                # Process image
                result = process_image(
                    img,
                    self._known_names,
                    self._known_encodings,
                    tolerance=tolerance,
                    show_distance=show_distance
                )
                
                # Save annotated image
                output_path = os.path.join(output_folder, filename)
                result['annotated_image'].save(output_path)
                
                # Count statistics
                faces = result['faces']
                total_faces += len(faces)
                total_matches += sum(1 for f in faces if f['name'] != 'Unknown')
                
                # Store result
                results.append({
                    'file': file_path,
                    'output_file': output_path,
                    'faces': faces,
                    'warnings': result['warnings']
                })
                
                all_warnings.extend(result['warnings'])
                
            except Exception as e:
                warning = f"Error processing {filename}: {e}"
                all_warnings.append(warning)
                if self.warning_callback:
                    self.warning_callback(warning)
                results.append({
                    'file': file_path,
                    'output_file': None,
                    'faces': [],
                    'warnings': [warning]
                })
        
        return {
            'results': results,
            'total_processed': total_files,
            'total_faces_found': total_faces,
            'total_matches': total_matches,
            'warnings': all_warnings,
            'success': True,
            'error': None,
            'stopped': False
        }
    
    def process_single_image(
        self,
        image_path: str,
        output_path: str,
        tolerance: float = 0.6
    ) -> Dict[str, Any]:
        """
        Process a single image against loaded known people.
        
        Note: load_known_people must be called first.
        
        Args:
            image_path: Path to image to process
            output_path: Path to save annotated output image
            tolerance: Face distance threshold
            
        Returns:
            dict: Result dictionary with faces and warnings
        """
        if not self._known_names:
            return {
                'file': image_path,
                'faces': [],
                'warnings': ['No known people loaded. Call load_known_people first.'],
                'success': False
            }
        
        try:
            img = Image.open(image_path)
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            result = process_image(
                img,
                self._known_names,
                self._known_encodings,
                tolerance=tolerance
            )
            
            # Save annotated image
            result['annotated_image'].save(output_path)
            
            return {
                'file': image_path,
                'output_file': output_path,
                'faces': result['faces'],
                'warnings': result['warnings'],
                'success': True
            }
            
        except Exception as e:
            return {
                'file': image_path,
                'faces': [],
                'warnings': [str(e)],
                'success': False
            }
