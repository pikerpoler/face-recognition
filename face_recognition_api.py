# -*- coding: utf-8 -*-
"""
Core Face Recognition API - Pure logic, no file I/O

This module provides the core face recognition functionality without any
file I/O operations. It works with image data (PIL Images or numpy arrays)
and returns structured results.
"""

import numpy as np
import PIL.Image
from PIL import Image, ImageDraw
import face_recognition.api as face_recognition


def get_face_encoding_from_image(image, warning_callback=None, source_name="image"):
    """
    Extract face encoding from a single image.
    
    Args:
        image: PIL Image or numpy array
        warning_callback: Optional callback function for warnings
        source_name: Name to use in warning messages
        
    Returns:
        tuple: (name, encoding, warning) - encoding is None if no face found
    """
    if isinstance(image, Image.Image):
        image = np.array(image)
    
    encodings = face_recognition.face_encodings(image)
    warning = None
    
    if len(encodings) > 1:
        warning = f"More than one face found in {source_name}. Only considering the first face."
        if warning_callback:
            warning_callback(warning)
    
    if len(encodings) == 0:
        warning = f"No faces found in {source_name}. Ignoring."
        if warning_callback:
            warning_callback(warning)
        return None, warning
    
    return encodings[0], warning


def scan_known_people(images_with_names, warning_callback=None):
    """
    Process a list of images with associated names to build face encodings.
    
    Args:
        images_with_names: List of tuples (name, image) where image is PIL Image or numpy array
        warning_callback: Optional callback function for warnings
        
    Returns:
        tuple: (known_names, known_face_encodings, warnings)
    """
    known_names = []
    known_face_encodings = []
    warnings = []
    
    for name, image in images_with_names:
        encoding, warning = get_face_encoding_from_image(
            image, 
            warning_callback=warning_callback,
            source_name=name
        )
        
        if warning:
            warnings.append(warning)
        
        if encoding is not None:
            known_names.append(name)
            known_face_encodings.append(encoding)
    
    return known_names, known_face_encodings, warnings


def process_image(image, known_names, known_face_encodings, tolerance=0.6, max_size=1600, show_distance=False):
    """
    Process a single image to find and identify faces.
    
    Args:
        image: PIL Image or numpy array
        known_names: List of known person names
        known_face_encodings: List of known face encodings
        tolerance: Distance threshold for face matching (lower = stricter)
        max_size: Maximum dimension for image scaling (performance optimization)
        show_distance: Whether to display distance values on the image
        
    Returns:
        dict: {
            'faces': [{'location': (top, right, bottom, left), 'name': str, 'distance': float}],
            'annotated_image': PIL.Image,
            'matches': [{'name': str, 'distance': float, 'is_match': bool}],
            'warnings': [str]
        }
    """
    warnings = []
    
    # Convert to numpy array if needed
    if isinstance(image, Image.Image):
        image_array = np.array(image)
    else:
        image_array = image
    
    # Scale down image if it's giant so things run a little faster
    if max(image_array.shape) > max_size:
        pil_img = PIL.Image.fromarray(image_array)
        pil_img.thumbnail((max_size, max_size), PIL.Image.LANCZOS)
        image_array = np.array(pil_img)
    
    # Find all faces and face encodings in the image
    face_locations = face_recognition.face_locations(image_array)
    face_encodings = face_recognition.face_encodings(image_array, face_locations)
    
    # Convert the image to a PIL-format image so that we can draw on top of it
    pil_image = Image.fromarray(image_array)
    draw = ImageDraw.Draw(pil_image)
    
    faces = []
    all_matches = []
    
    # Loop through each face found in the image
    for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
        # See if the face is a match for the known face(s)
        matches = face_recognition.compare_faces(known_face_encodings, face_encoding, tolerance=tolerance)
        
        name = "Unknown"
        best_distance = None
        
        if known_face_encodings:
            # Use the known face with the smallest distance to the new face
            face_distances = face_recognition.face_distance(known_face_encodings, face_encoding)
            best_match_index = np.argmin(face_distances)
            best_distance = float(face_distances[best_match_index])
            
            if matches[best_match_index]:
                name = known_names[best_match_index]
            
            # Record all distances for this face
            for i, (is_match, known_name, distance) in enumerate(zip(matches, known_names, face_distances)):
                all_matches.append({
                    'name': known_name,
                    'distance': float(distance),
                    'is_match': is_match
                })
        
        faces.append({
            'location': (top, right, bottom, left),
            'name': name,
            'distance': best_distance
        })
        
        # Draw a box around the face using the Pillow module
        draw.rectangle(((left, top), (right, bottom)), outline=(0, 0, 255))
        
        # Draw a label with a name below the face
        # Calculate text height to accommodate distance if shown
        text_line_height = 16
        padding = 10
        label_height = text_line_height + padding if not (show_distance and best_distance is not None) else (text_line_height * 2 + padding)
        
        draw.rectangle(((left, bottom - label_height), (right, bottom)), fill=(0, 0, 255), outline=(0, 0, 255))
        
        # Draw text - if showing distance, use two lines
        if show_distance and best_distance is not None:
            # Draw name on first line
            draw.text((left + 6, bottom - label_height + 3), name, fill=(255, 255, 255, 255))
            # Draw distance on second line
            distance_text = f"d:{best_distance:.3f}"
            draw.text((left + 6, bottom - label_height + text_line_height + 3), distance_text, fill=(255, 255, 255, 255))
        else:
            # Single line - just the name
            draw.text((left + 6, bottom - label_height + 3), name, fill=(255, 255, 255, 255))
    
    # Remove the drawing library from memory as per the Pillow docs
    del draw
    
    if not faces:
        warnings.append("No faces found in image.")
    
    return {
        'faces': faces,
        'annotated_image': pil_image,
        'matches': all_matches,
        'warnings': warnings
    }


def compare_face_to_known(face_encoding, known_names, known_face_encodings, tolerance=0.6):
    """
    Compare a single face encoding against known faces.
    
    Args:
        face_encoding: Face encoding to compare
        known_names: List of known person names
        known_face_encodings: List of known face encodings
        tolerance: Distance threshold for face matching
        
    Returns:
        list: [{'name': str, 'distance': float, 'is_match': bool}]
    """
    if not known_face_encodings:
        return []
    
    distances = face_recognition.face_distance(known_face_encodings, face_encoding)
    results = []
    
    for name, distance in zip(known_names, distances):
        results.append({
            'name': name,
            'distance': float(distance),
            'is_match': distance <= tolerance
        })
    
    return results
