#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Face Recognition - CustomTkinter GUI

A modern-styled GUI using CustomTkinter for a polished look.
Provides folder selection via drag & drop or browse, tolerance adjustment, 
and progress display.

Requires: pip install customtkinter tkinterdnd2
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog
from typing import Optional

try:
    import customtkinter as ctk
except ImportError:
    print("CustomTkinter not installed. Install with: pip install customtkinter")
    import sys
    sys.exit(1)

# Try to import drag and drop support
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except ImportError:
    HAS_DND = False
    TkinterDnD = None
    DND_FILES = None
    print("Note: tkinterdnd2 not installed. Drag & drop disabled.")
    print("Install with: pip install tkinterdnd2")

from face_recognition_service import FaceRecognitionService
from ui_common import validate_folders, format_results


# Set appearance mode and color theme
ctk.set_appearance_mode("dark")  # "dark", "light", or "system"
ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"


# Define CTkDnD with delayed DnD initialization to avoid macOS menu crash
if HAS_DND and TkinterDnD is not None:
    class CTkDnD(ctk.CTk, TkinterDnD.DnDWrapper):
        """CustomTkinter window with delayed drag-and-drop support.
        
        DnD initialization is delayed to avoid crashes with macOS Tk menu
        initialization when bundled with PyInstaller.
        """
        
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = None
            self._dnd_ready = False
            self._dnd_ready_callbacks = []
            # Delay tkdnd loading until after window/menu is fully set up
            self.after(100, self._init_dnd)
        
        def _init_dnd(self):
            """Initialize drag-and-drop after window setup."""
            try:
                self.TkdndVersion = TkinterDnD._require(self)
                self._dnd_ready = True
                # Call any pending callbacks
                for callback in self._dnd_ready_callbacks:
                    try:
                        callback()
                    except Exception as e:
                        print(f"DnD callback error: {e}")
                self._dnd_ready_callbacks.clear()
            except Exception as e:
                print(f"DnD initialization failed: {e}")
                self._dnd_ready = False
        
        def on_dnd_ready(self, callback):
            """Register a callback to be called when DnD is ready."""
            if self._dnd_ready:
                callback()
            else:
                self._dnd_ready_callbacks.append(callback)
else:
    # Fallback: just use regular CTk with stub methods
    class CTkDnD(ctk.CTk):
        """Fallback CTk without DnD support."""
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = None
            self._dnd_ready = False
        
        def on_dnd_ready(self, callback):
            """No-op when DnD not available."""
            pass


class DropEntry(ctk.CTkFrame):
    """A CustomTkinter entry with drag & drop support."""
    
    def __init__(self, parent, text_var: tk.StringVar, placeholder: str, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        
        self.text_var = text_var
        self.placeholder = placeholder
        self._is_hovering = False
        self._dnd_setup_done = False
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        
        # Entry
        self.entry = ctk.CTkEntry(
            self,
            textvariable=text_var,
            placeholder_text=placeholder,
            height=36
        )
        self.entry.grid(row=0, column=0, sticky="ew", padx=(0, 10))
        
        # Browse button
        self.browse_btn = ctk.CTkButton(
            self,
            text="Browse",
            width=80,
            height=36,
            command=self._browse
        )
        self.browse_btn.grid(row=0, column=1)
        
        # Drop hint (will be updated when DnD is ready)
        self.hint_label = ctk.CTkLabel(
            self,
            text="",
            font=ctk.CTkFont(size=11),
            text_color="gray"
        )
        self.hint_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        
        # Setup drag and drop when ready (delayed to avoid macOS menu crash)
        if HAS_DND:
            self.after(150, self._try_setup_dnd)
    
    def _try_setup_dnd(self):
        """Try to setup DnD, retry if not ready yet."""
        if self._dnd_setup_done:
            return
        
        # Find root window
        root = self.winfo_toplevel()
        
        # Check if root has DnD ready
        if hasattr(root, '_dnd_ready') and root._dnd_ready:
            self._setup_dnd()
            self._dnd_setup_done = True
            self.hint_label.configure(text="📁 Drag & drop folder here")
        elif hasattr(root, 'on_dnd_ready'):
            # Register callback
            root.on_dnd_ready(self._delayed_setup_dnd)
        else:
            # Retry after a short delay
            self.after(100, self._try_setup_dnd)
    
    def _delayed_setup_dnd(self):
        """Called when DnD becomes ready."""
        if not self._dnd_setup_done:
            self._setup_dnd()
            self._dnd_setup_done = True
            self.hint_label.configure(text="📁 Drag & drop folder here")
    
    def _setup_dnd(self):
        """Setup drag and drop handlers."""
        # Register drop targets - use the underlying tk widget
        self.entry._entry.drop_target_register(DND_FILES)
        self.entry._entry.dnd_bind('<<Drop>>', self._on_drop)
        self.entry._entry.dnd_bind('<<DragEnter>>', self._on_drag_enter)
        self.entry._entry.dnd_bind('<<DragLeave>>', self._on_drag_leave)
        
        # Also register the frame itself
        self.drop_target_register(DND_FILES)
        self.dnd_bind('<<Drop>>', self._on_drop)
        self.dnd_bind('<<DragEnter>>', self._on_drag_enter)
        self.dnd_bind('<<DragLeave>>', self._on_drag_leave)
    
    def _on_drop(self, event):
        """Handle file/folder drop."""
        path = event.data
        
        # Clean up the path
        if path.startswith('{') and path.endswith('}'):
            path = path[1:-1]
        
        if '\n' in path:
            path = path.split('\n')[0]
        
        path = path.strip()
        
        # Set the path
        if os.path.isdir(path):
            self.text_var.set(path)
        elif os.path.isfile(path):
            self.text_var.set(os.path.dirname(path))
        
        self._on_drag_leave(None)
        return event.action
    
    def _on_drag_enter(self, event):
        """Visual feedback when dragging over."""
        self._is_hovering = True
        self.entry.configure(border_color="#1f6aa5")
        self.hint_label.configure(text="📂 Drop folder here!", text_color="#1f6aa5")
        return event.action
    
    def _on_drag_leave(self, event):
        """Reset visual feedback."""
        self._is_hovering = False
        self.entry.configure(border_color=None)
        if getattr(self, '_dnd_setup_done', False):
            self.hint_label.configure(text="📁 Drag & drop folder here", text_color="gray")
    
    def _browse(self):
        """Open folder browser dialog."""
        folder = filedialog.askdirectory(
            title="Select Folder",
            initialdir=self.text_var.get() or os.path.expanduser("~")
        )
        if folder:
            self.text_var.set(folder)


class FaceRecognitionApp(CTkDnD):
    """Main application window for face recognition with modern styling."""
    
    def __init__(self):
        super().__init__()
        
        self.title("Face Recognition")
        self.geometry("800x900")
        self.minsize(720, 800)
        
        # Variables
        self.known_folder = tk.StringVar()
        self.unknown_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.tolerance = tk.DoubleVar(value=0.6)
        self.show_distance = tk.BooleanVar(value=False)
        self.is_processing = False
        self.processing_thread: Optional[threading.Thread] = None
        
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
        self.title_label.grid(row=0, column=0, padx=20, pady=(20, 5))
        
        # Subtitle with drag & drop status
        dnd_text = "Drag & drop folders or browse to select" if HAS_DND else "Browse to select folders"
        self.subtitle_label = ctk.CTkLabel(
            self,
            text=dnd_text,
            font=ctk.CTkFont(size=13),
            text_color="gray"
        )
        self.subtitle_label.grid(row=1, column=0, padx=20, pady=(0, 15))
        
        # Folders Frame
        self.folders_frame = ctk.CTkFrame(self)
        self.folders_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.folders_frame.grid_columnconfigure(0, weight=1)
        
        # Known people folder
        ctk.CTkLabel(
            self.folders_frame,
            text="Known People Folder:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        self.known_drop = DropEntry(
            self.folders_frame,
            self.known_folder,
            "Folder with images of known people..."
        )
        self.known_drop.grid(row=1, column=0, padx=15, pady=(0, 10), sticky="ew")
        
        # Unknown pictures folder
        ctk.CTkLabel(
            self.folders_frame,
            text="Unknown Pictures Folder:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=2, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.unknown_drop = DropEntry(
            self.folders_frame,
            self.unknown_folder,
            "Folder with images to identify..."
        )
        self.unknown_drop.grid(row=3, column=0, padx=15, pady=(0, 10), sticky="ew")
        
        # Output folder
        ctk.CTkLabel(
            self.folders_frame,
            text="Output Folder:",
            font=ctk.CTkFont(size=13, weight="bold")
        ).grid(row=4, column=0, padx=15, pady=(10, 5), sticky="w")
        
        self.output_drop = DropEntry(
            self.folders_frame,
            self.output_folder,
            "Folder for output images..."
        )
        self.output_drop.grid(row=5, column=0, padx=15, pady=(0, 15), sticky="ew")
        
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
            text="(lower = stricter)",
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
        
        # Button frame for RUN and STOP buttons
        self.button_frame = ctk.CTkFrame(self)
        self.button_frame.grid(row=4, column=0, padx=20, pady=15)
        self.button_frame.grid_columnconfigure(0, weight=1)
        self.button_frame.grid_columnconfigure(1, weight=1)
        
        # Run button
        self.run_btn = ctk.CTkButton(
            self.button_frame,
            text="RUN PROGRAM",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            command=self._run_recognition
        )
        self.run_btn.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        
        # Stop button (always visible, but disabled initially)
        self.stop_btn = ctk.CTkButton(
            self.button_frame,
            text="STOP",
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            fg_color="gray",
            hover_color="darkgray",
            command=self._stop_processing,
            state="disabled"
        )
        self.stop_btn.grid(row=0, column=1, padx=(10, 0), sticky="ew")
        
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
            # Show validation errors in results area instead of popup
            error_text = "\n".join(["  " + e for e in errors])
            self._set_results("=" * 50 + "\n  VALIDATION ERROR\n" + "=" * 50 + "\n\n" + error_text)
            return
        
        # Start processing
        self.is_processing = True
        self.run_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal", fg_color="red", hover_color="darkred")
        self._set_results("")
        self.progress_bar.set(0)
        self.progress_label.configure(text="Starting...")
        
        # Run in background thread
        self.processing_thread = threading.Thread(target=self._process_images, daemon=True)
        self.processing_thread.start()
    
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
    
    def _stop_processing(self):
        """Stop the current processing operation."""
        if self.service and self.is_processing:
            self.service.stop_processing()
            self.progress_label.configure(text="Stopping...")
    
    def _processing_complete(self, result: dict):
        """Handle processing completion (called on main thread)."""
        self.is_processing = False
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled", fg_color="gray", hover_color="darkgray")
        
        # Check if processing was stopped
        stopped = result.get('stopped', False)
        
        if stopped:
            self.progress_label.configure(text="Stopped")
            self.progress_bar.set(result.get('total_processed', 0) / max(result.get('total_processed', 1), 1))
            
            # Format results with stop message
            output_lines = []
            output_lines.append("=" * 50)
            output_lines.append("  PROCESSING STOPPED BY USER")
            output_lines.append("=" * 50)
            output_lines.append("")
            output_lines.append(f"  Images processed:  {result.get('total_processed', 0)}")
            output_lines.append(f"  Faces found:       {result.get('total_faces_found', 0)}")
            output_lines.append(f"  Matches:           {result.get('total_matches', 0)}")
            output_lines.append("")
            
            if result.get('results'):
                output_lines.append("-" * 50)
                output_lines.append("  PARTIAL RESULTS")
                output_lines.append("-" * 50)
                output_lines.append("")
                
                # Add partial results
                formatted = format_results(result['results'], self.show_distance.get())
                output_lines.append(formatted)
            
            # Add warnings if any
            if result.get('warnings'):
                output_lines.append("")
                output_lines.append("-" * 50)
                output_lines.append("  WARNINGS")
                output_lines.append("-" * 50)
                for w in result['warnings']:
                    output_lines.append(f"  • {w}")
            
            self._set_results("\n".join(output_lines))
        
        elif result['success']:
            self.progress_label.configure(text="Complete!")
            self.progress_bar.set(1)
            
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
            output_lines.append(f"  Output saved to:   {self.output_folder.get()}")
            output_lines.append("")
            output_lines.append("-" * 50)
            output_lines.append("  DETAILED RESULTS")
            output_lines.append("-" * 50)
            output_lines.append("")
            
            # Add detailed results
            formatted = format_results(result['results'], self.show_distance.get())
            output_lines.append(formatted)
            
            # Add warnings if any
            if result.get('warnings'):
                output_lines.append("")
                output_lines.append("-" * 50)
                output_lines.append("  WARNINGS")
                output_lines.append("-" * 50)
                for w in result['warnings']:
                    output_lines.append(f"  • {w}")
            
            self._set_results("\n".join(output_lines))
        else:
            self.progress_label.configure(text="Failed")
            self.progress_bar.set(0)
            
            # Format error message
            output_lines = []
            output_lines.append("=" * 50)
            output_lines.append("  ERROR")
            output_lines.append("=" * 50)
            output_lines.append("")
            output_lines.append(f"  {result.get('error', 'Unknown error')}")
            output_lines.append("")
            
            if result.get('warnings'):
                output_lines.append("-" * 50)
                output_lines.append("  WARNINGS")
                output_lines.append("-" * 50)
                for w in result['warnings']:
                    output_lines.append(f"  • {w}")
            
            self._set_results("\n".join(output_lines))
    
    def _processing_error(self, error: str):
        """Handle processing error (called on main thread)."""
        self.is_processing = False
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled", fg_color="gray", hover_color="darkgray")
        self.progress_label.configure(text="Error")
        self.progress_bar.set(0)
        
        # Format error message in results area
        output_lines = []
        output_lines.append("=" * 50)
        output_lines.append("  ERROR")
        output_lines.append("=" * 50)
        output_lines.append("")
        output_lines.append(f"  {error}")
        output_lines.append("")
        
        self._set_results("\n".join(output_lines))


def main():
    """Run the application."""
    app = FaceRecognitionApp()
    app.mainloop()


if __name__ == "__main__":
    main()
