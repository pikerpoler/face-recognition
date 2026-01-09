#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Face Recognition - CustomTkinter GUI

A modern-styled GUI using CustomTkinter for a polished look.
Provides folder selection, tolerance adjustment, and progress display.

Requires: pip install customtkinter
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Optional

try:
    import customtkinter as ctk
except ImportError:
    print("CustomTkinter not installed. Install with: pip install customtkinter")
    print("Falling back to standard Tkinter...")
    import sys
    sys.exit(1)

from face_recognition_service import FaceRecognitionService
from ui_common import validate_folders, format_results


# Set appearance mode and color theme
ctk.set_appearance_mode("dark")  # "dark", "light", or "system"
ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"


class FaceRecognitionApp(ctk.CTk):
    """Main application window for face recognition with modern styling."""
    
    def __init__(self):
        super().__init__()
        
        self.title("Face Recognition")
        self.geometry("750x700")
        self.minsize(650, 600)
        
        # Variables
        self.known_folder = tk.StringVar()
        self.unknown_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.tolerance = tk.DoubleVar(value=0.6)
        self.show_distance = tk.BooleanVar(value=False)
        self.is_processing = False
        
        # Service instance
        self.service: Optional[FaceRecognitionService] = None
        
        # Build UI
        self._create_widgets()
    
    def _create_widgets(self):
        """Create all UI widgets."""
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(5, weight=1)
        
        # Title
        self.title_label = ctk.CTkLabel(
            self,
            text="Face Recognition",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 10))
        
        # Subtitle
        self.subtitle_label = ctk.CTkLabel(
            self,
            text="Identify faces in images using machine learning",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 20))
        
        # Folders Frame
        self.folders_frame = ctk.CTkFrame(self)
        self.folders_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.folders_frame.grid_columnconfigure(1, weight=1)
        
        # Known people folder
        ctk.CTkLabel(
            self.folders_frame,
            text="Known People Folder:",
            font=ctk.CTkFont(size=13)
        ).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        self.known_entry = ctk.CTkEntry(
            self.folders_frame,
            textvariable=self.known_folder,
            placeholder_text="Select folder with known faces...",
            width=400
        )
        self.known_entry.grid(row=0, column=1, padx=5, pady=(15, 5), sticky="ew")
        
        self.known_btn = ctk.CTkButton(
            self.folders_frame,
            text="Browse",
            width=80,
            command=lambda: self._browse_folder(self.known_folder)
        )
        self.known_btn.grid(row=0, column=2, padx=(5, 15), pady=(15, 5))
        
        # Unknown pictures folder
        ctk.CTkLabel(
            self.folders_frame,
            text="Unknown Pictures Folder:",
            font=ctk.CTkFont(size=13)
        ).grid(row=1, column=0, padx=15, pady=5, sticky="w")
        
        self.unknown_entry = ctk.CTkEntry(
            self.folders_frame,
            textvariable=self.unknown_folder,
            placeholder_text="Select folder with images to identify...",
            width=400
        )
        self.unknown_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        
        self.unknown_btn = ctk.CTkButton(
            self.folders_frame,
            text="Browse",
            width=80,
            command=lambda: self._browse_folder(self.unknown_folder)
        )
        self.unknown_btn.grid(row=1, column=2, padx=(5, 15), pady=5)
        
        # Output folder
        ctk.CTkLabel(
            self.folders_frame,
            text="Output Folder:",
            font=ctk.CTkFont(size=13)
        ).grid(row=2, column=0, padx=15, pady=(5, 15), sticky="w")
        
        self.output_entry = ctk.CTkEntry(
            self.folders_frame,
            textvariable=self.output_folder,
            placeholder_text="Select folder for output images...",
            width=400
        )
        self.output_entry.grid(row=2, column=1, padx=5, pady=(5, 15), sticky="ew")
        
        self.output_btn = ctk.CTkButton(
            self.folders_frame,
            text="Browse",
            width=80,
            command=lambda: self._browse_folder(self.output_folder)
        )
        self.output_btn.grid(row=2, column=2, padx=(5, 15), pady=(5, 15))
        
        # Options Frame
        self.options_frame = ctk.CTkFrame(self)
        self.options_frame.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.options_frame.grid_columnconfigure(1, weight=1)
        
        # Tolerance slider
        ctk.CTkLabel(
            self.options_frame,
            text="Tolerance:",
            font=ctk.CTkFont(size=13)
        ).grid(row=0, column=0, padx=15, pady=15, sticky="w")
        
        self.tolerance_slider = ctk.CTkSlider(
            self.options_frame,
            from_=0.1,
            to=1.0,
            variable=self.tolerance,
            width=300,
            command=self._update_tolerance_label
        )
        self.tolerance_slider.grid(row=0, column=1, padx=10, pady=15, sticky="w")
        
        self.tolerance_value_label = ctk.CTkLabel(
            self.options_frame,
            text="0.60",
            font=ctk.CTkFont(size=13, weight="bold"),
            width=50
        )
        self.tolerance_value_label.grid(row=0, column=2, padx=5, pady=15)
        
        ctk.CTkLabel(
            self.options_frame,
            text="(lower = stricter matching)",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        ).grid(row=0, column=3, padx=(0, 15), pady=15)
        
        # Show distance checkbox
        self.show_distance_check = ctk.CTkCheckBox(
            self.options_frame,
            text="Show distance values in results",
            variable=self.show_distance,
            font=ctk.CTkFont(size=13)
        )
        self.show_distance_check.grid(row=1, column=0, columnspan=4, padx=15, pady=(0, 15), sticky="w")
        
        # Run button
        self.run_btn = ctk.CTkButton(
            self,
            text="RUN PROGRAM",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            command=self._run_recognition
        )
        self.run_btn.grid(row=4, column=0, padx=20, pady=15)
        
        # Progress Frame
        self.progress_frame = ctk.CTkFrame(self)
        self.progress_frame.grid(row=5, column=0, padx=20, pady=10, sticky="nsew")
        self.progress_frame.grid_columnconfigure(0, weight=1)
        self.progress_frame.grid_rowconfigure(1, weight=1)
        
        # Progress bar and label
        self.progress_label = ctk.CTkLabel(
            self.progress_frame,
            text="Ready",
            font=ctk.CTkFont(size=12)
        )
        self.progress_label.grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame,
            width=500
        )
        self.progress_bar.grid(row=0, column=0, padx=15, pady=(15, 5), sticky="e")
        self.progress_bar.set(0)
        
        # Results textbox
        self.results_text = ctk.CTkTextbox(
            self.progress_frame,
            font=ctk.CTkFont(family="Courier", size=12),
            wrap="word"
        )
        self.results_text.grid(row=1, column=0, padx=15, pady=(10, 15), sticky="nsew")
        self.results_text.insert("1.0", "Results will appear here...")
        self.results_text.configure(state="disabled")
        
        # Theme toggle
        self.theme_btn = ctk.CTkButton(
            self,
            text="Toggle Theme",
            width=100,
            height=28,
            font=ctk.CTkFont(size=11),
            fg_color="transparent",
            border_width=1,
            command=self._toggle_theme
        )
        self.theme_btn.grid(row=6, column=0, padx=20, pady=(5, 15), sticky="e")
    
    def _browse_folder(self, var: tk.StringVar):
        """Open folder browser dialog."""
        folder = filedialog.askdirectory(
            title="Select Folder",
            initialdir=var.get() or os.path.expanduser("~")
        )
        if folder:
            var.set(folder)
    
    def _update_tolerance_label(self, value):
        """Update the tolerance value display."""
        self.tolerance_value_label.configure(text=f"{float(value):.2f}")
    
    def _toggle_theme(self):
        """Toggle between light and dark mode."""
        current = ctk.get_appearance_mode()
        new_mode = "light" if current == "Dark" else "dark"
        ctk.set_appearance_mode(new_mode)
    
    def _set_results(self, text: str):
        """Set the results text area content."""
        self.results_text.configure(state="normal")
        self.results_text.delete("1.0", "end")
        self.results_text.insert("1.0", text)
        self.results_text.configure(state="disabled")
    
    def _update_progress(self, current: int, total: int, filename: str):
        """Update progress bar and label (called from worker thread)."""
        def update():
            progress = current / total if total > 0 else 0
            self.progress_bar.set(progress)
            self.progress_label.configure(text=f"Processing {current}/{total}: {filename}")
        
        self.after(0, update)
    
    def _run_recognition(self):
        """Start the face recognition process."""
        if self.is_processing:
            return
        
        # Validate inputs
        known = self.known_folder.get()
        unknown = self.unknown_folder.get()
        output = self.output_folder.get()
        
        valid, errors = validate_folders(known, unknown, output)
        if not valid:
            messagebox.showerror("Validation Error", "\n".join(errors))
            return
        
        # Start processing
        self.is_processing = True
        self.run_btn.configure(state="disabled")
        self._set_results("")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Starting...")
        
        # Run in background thread
        thread = threading.Thread(target=self._process_images, daemon=True)
        thread.start()
    
    def _process_images(self):
        """Process images (runs in background thread)."""
        try:
            # Create service with warning callback
            warnings = []
            def warning_callback(msg):
                warnings.append(msg)
            
            self.service = FaceRecognitionService(warning_callback=warning_callback)
            
            # Process folders
            result = self.service.process_folders(
                known_people_folder=self.known_folder.get(),
                unknown_people_folder=self.unknown_folder.get(),
                output_folder=self.output_folder.get(),
                tolerance=self.tolerance.get(),
                show_distance=self.show_distance.get(),
                progress_callback=self._update_progress
            )
            
            # Update UI on main thread
            self.after(0, lambda: self._processing_complete(result))
            
        except Exception as e:
            self.after(0, lambda: self._processing_error(str(e)))
    
    def _processing_complete(self, result: dict):
        """Handle processing completion (called on main thread)."""
        self.is_processing = False
        self.run_btn.configure(state="normal")
        self.progress_bar.set(1)
        
        if result['success']:
            self.progress_label.configure(text="Complete!")
            
            # Format results
            output_lines = []
            output_lines.append("=" * 50)
            output_lines.append("  FACE RECOGNITION COMPLETE")
            output_lines.append("=" * 50)
            output_lines.append("")
            output_lines.append(f"  Images processed:  {result['total_processed']}")
            output_lines.append(f"  Faces found:       {result['total_faces_found']}")
            output_lines.append(f"  Matches:           {result['total_matches']}")
            output_lines.append("")
            output_lines.append("-" * 50)
            output_lines.append("  DETAILED RESULTS")
            output_lines.append("-" * 50)
            output_lines.append("")
            
            # Add detailed results
            formatted = format_results(result['results'], self.show_distance.get())
            output_lines.append(formatted)
            
            # Add warnings if any
            if result['warnings']:
                output_lines.append("")
                output_lines.append("-" * 50)
                output_lines.append("  WARNINGS")
                output_lines.append("-" * 50)
                for w in result['warnings']:
                    output_lines.append(f"  • {w}")
            
            self._set_results("\n".join(output_lines))
            
            # Show success message
            messagebox.showinfo(
                "Complete",
                f"Processing complete!\n\n"
                f"Processed: {result['total_processed']} images\n"
                f"Faces found: {result['total_faces_found']}\n"
                f"Matches: {result['total_matches']}\n\n"
                f"Output saved to:\n{self.output_folder.get()}"
            )
        else:
            self.progress_label.configure(text="Failed")
            self._set_results(f"Error: {result['error']}")
            messagebox.showerror("Error", result['error'])
    
    def _processing_error(self, error: str):
        """Handle processing error (called on main thread)."""
        self.is_processing = False
        self.run_btn.configure(state="normal")
        self.progress_label.configure(text="Error")
        self._set_results(f"Error: {error}")
        messagebox.showerror("Error", error)


def main():
    """Run the application."""
    app = FaceRecognitionApp()
    app.mainloop()


if __name__ == "__main__":
    main()
