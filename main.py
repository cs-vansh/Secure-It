#!/usr/bin/env python3
"""
PDF Redaction & Encryption Tool
A comprehensive GUI application for PDF redaction and batch encryption
Features:
1. Adobe Acrobat-like PDF redaction capabilities
2. Batch PDF encryption with dual passwords (viewing and permission)
3. Modern tkinter-based GUI
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import os
import threading
from pathlib import Path
import io
import tempfile
import json
import subprocess
import platform
import sys

# Try to import required packages with error handling
try:
    import fitz  # PyMuPDF
    FITZ_AVAILABLE = True
except ImportError:
    print("PyMuPDF not found. Please install it with: pip install PyMuPDF")
    FITZ_AVAILABLE = False

try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    print("PIL not found. Please install it with: pip install Pillow")
    PIL_AVAILABLE = False

if not FITZ_AVAILABLE or not PIL_AVAILABLE:
    print("Please install missing dependencies and restart the application.")
    exit(1)

def debug(msg):
    print(f"[DEBUG] {msg}", file=sys.stderr)

class PDFRedactionApp:
    def __init__(self, root):
        debug("Initializing PDFRedactionApp")
        self.root = root
        self.root.title("Secure-It")
        self.root.geometry("1400x900")
        self.root.configure(bg="#f0f0f0")
        try:
            self.root.state('zoomed')
            debug("Window maximized (zoomed)")
        except Exception as e:
            debug(f"Window maximize fallback: {e}")
            self.root.update_idletasks()
            w, h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
            self.root.geometry(f"{w}x{h}+0+0")
        self._init_vars()
        self._load_settings()
        self._setup_styles()
        self._create_main_interface()
        debug("PDFRedactionApp initialized")

    def _init_vars(self):
        debug("Initializing variables")
        # Variables
        self.current_pdf_path = None
        self.pdf_document = None
        self.current_page = 0
        self.zoom_level = 1.0
        self.redaction_areas = []  # List of redaction rectangles
        self.is_redacting = False
        self.start_x = None
        self.start_y = None
        
        # Initialize default paths for settings
        self.config_file = os.path.join(os.path.expanduser("~"), ".pdf_redaction_tool_config.json")
        
        # Initialize default values before loading settings
        try:
            self.redacted_pdf_path = self.get_default_redacted_dir()
            self.encrypted_pdf_path = self.get_default_encrypted_dir()
        except Exception as e:
            print(f"Warning: Could not initialize default directories: {e}")
            # Fallback to basic paths without testing
            self.redacted_pdf_path = os.path.join(os.path.expanduser("~"), "Downloads", "Redacted_PDFs")
            self.encrypted_pdf_path = os.path.join(os.path.expanduser("~"), "Downloads", "Encrypted_PDFs")
        
        self.permanent_owner_password = ''
        
        # Don't load settings here - it's called separately in __init__
    
    def _load_settings(self):
        debug("Loading settings")
        """Load settings from config file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    self.redacted_pdf_path = config.get('redacted_pdf_path', self.redacted_pdf_path)
                    self.encrypted_pdf_path = config.get('encrypted_pdf_path', self.encrypted_pdf_path)
                    self.permanent_owner_password = config.get('permanent_owner_password', self.permanent_owner_password)
                    # Ensure directories exist with error handling
                    try:
                        os.makedirs(self.redacted_pdf_path, exist_ok=True)
                        os.makedirs(self.encrypted_pdf_path, exist_ok=True)
                    except Exception as dir_error:
                        print(f"Warning: Could not create directories: {dir_error}")
        except Exception as e:
            print(f"Error loading settings: {e}")
            # Keep the default values that were already set
    
    def _save_settings(self):
        debug("Saving settings")
        """Save settings to config file"""
        try:
            config = {
                'redacted_pdf_path': self.redacted_pdf_path,
                'encrypted_pdf_path': self.encrypted_pdf_path,
                'permanent_owner_password': self.permanent_owner_password
            }
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")
        
    def get_default_redacted_dir(self):
        """Get default redacted PDF directory with fallback options"""
        try:
            # First preference: Downloads/Redacted_PDFs
            downloads_path = os.path.join(os.path.expanduser("~"), "Downloads", "Redacted_PDFs")
            # Test if we can create the directory
            os.makedirs(downloads_path, exist_ok=True)
            # Test write permissions
            test_file = os.path.join(downloads_path, ".test_write")
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            return downloads_path
        except (OSError, PermissionError):
            try:
                # Second preference: Desktop/Redacted_PDFs (original behavior)
                desktop_path = os.path.join(os.path.expanduser("~"), "Desktop", "Redacted_PDFs")
                os.makedirs(desktop_path, exist_ok=True)
                # Test write permissions
                test_file = os.path.join(desktop_path, ".test_write")
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
                return desktop_path
            except (OSError, PermissionError):
                # Final fallback: System temp directory
                return os.path.join(tempfile.gettempdir(), "Redacted_PDFs")
    
    def get_default_encrypted_dir(self):
        """Get default encrypted PDF directory with fallback options"""
        try:
            # First preference: Downloads/Encrypted_PDFs
            downloads_path = os.path.join(os.path.expanduser("~"), "Downloads", "Encrypted_PDFs")
            # Test if we can create the directory
            os.makedirs(downloads_path, exist_ok=True)
            # Test write permissions
            test_file = os.path.join(downloads_path, ".test_write")
            with open(test_file, 'w') as f:
                f.write("test")
            os.remove(test_file)
            return downloads_path
        except (OSError, PermissionError):
            try:
                # Second preference: Desktop/Encrypted_PDFs (original behavior)
                desktop_path = os.path.join(os.path.expanduser("~"), "Desktop", "Encrypted_PDFs")
                os.makedirs(desktop_path, exist_ok=True)
                # Test write permissions
                test_file = os.path.join(desktop_path, ".test_write")
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
                return desktop_path
            except (OSError, PermissionError):
                # Final fallback: System temp directory
                return os.path.join(tempfile.gettempdir(), "Encrypted_PDFs")
    
    def open_settings_dialog(self):
        debug("Open settings dialog called")
        """Open settings dialog for configuring default paths"""
        settings_window = tk.Toplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("750x600")
        settings_window.resizable(True, True)
        
        # Make window modal
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # Center the window
        settings_window.update_idletasks()
        x = (settings_window.winfo_screenwidth() // 2) - (750 // 2)
        y = (settings_window.winfo_screenheight() // 2) - (600 // 2)
        settings_window.geometry(f"750x600+{x}+{y}")
        
        # Main frame with padding
        main_frame = ttk.Frame(settings_window, padding=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title
        title_label = ttk.Label(main_frame, text="Settings", 
                               font=('Arial', 16, 'bold'))
        title_label.pack(pady=(0, 20))
        
        # Redacted PDFs section
        redacted_frame = ttk.LabelFrame(main_frame, text="📄 Redacted PDFs", padding=15)
        redacted_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(redacted_frame, text="Default folder for saving redacted PDFs:",
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        
        redacted_path_frame = ttk.Frame(redacted_frame)
        redacted_path_frame.pack(fill=tk.X, pady=5)
        
        self.redacted_path_var = tk.StringVar(value=self.redacted_pdf_path)
        redacted_entry = ttk.Entry(redacted_path_frame, textvariable=self.redacted_path_var,
                                  font=('Arial', 12))  # Increased font size
        redacted_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(redacted_path_frame, text="Browse", 
                  command=lambda: self.browse_settings_folder(self.redacted_path_var),
                  style='Tab.TButton').pack(side=tk.RIGHT)
        
        # Encrypted PDFs section
        encrypted_frame = ttk.LabelFrame(main_frame, text="🔒 Encrypted PDFs", padding=15)
        encrypted_frame.pack(fill=tk.X, pady=(0, 15))
        
        ttk.Label(encrypted_frame, text="Default folder for saving encrypted PDFs:",
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(0, 5))
        
        encrypted_path_frame = ttk.Frame(encrypted_frame)
        encrypted_path_frame.pack(fill=tk.X, pady=5)
        
        self.encrypted_path_var = tk.StringVar(value=self.encrypted_pdf_path)
        encrypted_entry = ttk.Entry(encrypted_path_frame, textvariable=self.encrypted_path_var,
                                   font=('Arial', 12))  # Increased font size
        encrypted_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        ttk.Button(encrypted_path_frame, text="Browse", 
                  command=lambda: self.browse_settings_folder(self.encrypted_path_var),
                  style='Tab.TButton').pack(side=tk.RIGHT)
        
        # Permanent Owner Password section
        ttk.Label(encrypted_frame, text="Default Owner Password (for permissions):",
                 font=('Arial', 10, 'bold')).pack(anchor=tk.W, pady=(15, 5))
        
        password_frame = ttk.Frame(encrypted_frame)
        password_frame.pack(fill=tk.X, pady=5)
        
        self.permanent_owner_password_var = tk.StringVar(value=self.permanent_owner_password)
        password_entry = ttk.Entry(password_frame, textvariable=self.permanent_owner_password_var,
                                  font=('Arial', 12))  # Password visible in cleartext
        password_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Password info
        ttk.Label(encrypted_frame, text="This password will be automatically filled as the Owner Password when encrypting.",
                 font=('Arial', 9), foreground="gray").pack(anchor=tk.W, pady=(2, 0))

        # Info section
        info_frame = ttk.Frame(main_frame)
        info_frame.pack(fill=tk.X, pady=(0, 20))
        
        info_text = ("These default locations will be used when saving files. You can always change "
                    "the location in the save dialog. Settings are automatically saved.")
        info_label = ttk.Label(info_frame, text=info_text, font=('Arial', 9), 
                              foreground="gray", wraplength=650)
        info_label.pack(anchor=tk.W)
        
        # Buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Define button functions within dialog scope
        def reset_paths():
            """Reset paths to default values and automatically save"""
            self.redacted_path_var.set(self.get_default_redacted_dir())
            self.encrypted_path_var.set(self.get_default_encrypted_dir())
            # Automatically save the reset values
            self.redacted_pdf_path = self.redacted_path_var.get()
            self.encrypted_pdf_path = self.encrypted_path_var.get()
            # Create directories if they don't exist
            try:
                os.makedirs(self.redacted_pdf_path, exist_ok=True)
                os.makedirs(self.encrypted_pdf_path, exist_ok=True)
                # Update the encryption tab's output directory variable if it exists
                if hasattr(self, 'output_dir_var'):
                    self.output_dir_var.set(self.encrypted_pdf_path)
                # Save settings to file for persistence
                self._save_settings()
                messagebox.showinfo("Reset", "Default paths restored")
            except Exception as e:
                messagebox.showerror("Error", f"Could not create directories: {str(e)}")
        
        def save_and_close():
            """Save settings and close dialog"""
            self.save_settings(settings_window)
        
        # Reset button on the left
        ttk.Button(button_frame, text="🔄 Reset to Default Paths", 
                  command=reset_paths,
                  style='Tab.TButton').pack(side=tk.LEFT)
        
        # Close and Save buttons on the right
        ttk.Button(button_frame, text="Cancel", 
                  command=settings_window.destroy,
                  style='Tab.TButton').pack(side=tk.RIGHT, padx=(10, 0))
        
        ttk.Button(button_frame, text="💾 Save Settings", 
                  command=save_and_close,
                  style='Action.TButton').pack(side=tk.RIGHT)
    
    def browse_settings_folder(self, path_var):
        """Browse for folder in settings dialog"""
        directory = filedialog.askdirectory(title="Select Default Save Folder",
                                           initialdir=path_var.get())
        if directory:
            path_var.set(directory)
    
    def save_settings(self, settings_window):
        """Save settings and close dialog"""
        # Update the stored paths
        self.redacted_pdf_path = self.redacted_path_var.get()
        self.encrypted_pdf_path = self.encrypted_path_var.get()
        # Update the permanent owner password
        self.permanent_owner_password = self.permanent_owner_password_var.get()
        
        # Create directories if they don't exist
        try:
            os.makedirs(self.redacted_pdf_path, exist_ok=True)
            os.makedirs(self.encrypted_pdf_path, exist_ok=True)
        except Exception as e:
            messagebox.showerror("Error", f"Could not create directories: {str(e)}")
            return
        
        # Update the encryption tab's output directory variable if it exists
        if hasattr(self, 'output_dir_var'):
            self.output_dir_var.set(self.encrypted_pdf_path)
        
        # Update the encryption tab's owner password variable if it exists
        if hasattr(self, 'owner_password_var'):
            self.owner_password_var.set(self.permanent_owner_password)
        
        # Save settings to file for persistence
        self._save_settings()
        
        messagebox.showinfo("Saved", "Settings updated")
        settings_window.destroy()
    
    def _setup_styles(self):
        debug("Setting up styles")
        """Configure ttk styles for a modern look"""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure button styles
        style.configure('Action.TButton', 
                       font=('Arial', 10, 'bold'),
                       padding=(10, 5))
        
        style.configure('Tab.TButton',
                       font=('Arial', 9),
                       padding=(8, 4))
        
    def _create_main_interface(self):
        debug("Creating main interface")
        """Create the main application interface"""
        # Create main notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tabs
        self._create_redaction_tab()
        self._create_encryption_tab()
        
    def detect_signatures(self):
        debug("Creating main interface")
        """Create the main application interface"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tabs
        self._create_redaction_tab()
        self._create_encryption_tab()
    
    def _create_redaction_tab(self):
        debug("Creating redaction tab")
        """Create the PDF redaction tab"""
        redaction_frame = ttk.Frame(self.notebook)
        self.notebook.add(redaction_frame, text="PDF Redaction")
        
        # Top toolbar
        toolbar = ttk.Frame(redaction_frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        # File operations
        ttk.Button(toolbar, text="Open PDF", command=self.open_pdf,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)

        # Quality selection
        ttk.Label(toolbar, text="Quality:").pack(side=tk.LEFT, padx=(10,2))
        self.quality_var = tk.StringVar(value="Balanced (2x2)")
        quality_options = [
            "Most Storage Efficient (1x1)",
            "Balanced (2x2)",
            "High Quality (3x3)",
            "Best Resolution (4x4)"
        ]
        quality_combo = ttk.Combobox(toolbar, textvariable=self.quality_var, values=quality_options, state="readonly", width=22)
        quality_combo.pack(side=tk.LEFT, padx=2)

        ttk.Button(toolbar, text="Save Redacted PDF", command=self.save_redacted_pdf,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # Redaction tools
        self.redact_button = ttk.Button(toolbar, text="Enable Redaction", 
                                       command=self.toggle_redaction,
                                       style='Action.TButton')
        self.redact_button.pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="Clear All Redactions", command=self.clear_redactions,
                  style='Tab.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Button(toolbar, text="Undo Last Redaction", command=self.undo_last_redaction,
                  style='Tab.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # Zoom controls - Add fit-to-screen option
        ttk.Label(toolbar, text="Zoom:").pack(side=tk.LEFT, padx=5)
        self.zoom_var = tk.StringVar(value="Fit to Screen")
        zoom_combo = ttk.Combobox(toolbar, textvariable=self.zoom_var, 
                                 values=["Fit to Screen", "50%", "75%", "100%", "125%", "150%", "200%"],
                                 width=12, state="readonly")
        zoom_combo.pack(side=tk.LEFT, padx=5)
        zoom_combo.bind('<<ComboboxSelected>>', self.on_zoom_change)
        
        # Settings button on the right
        ttk.Button(toolbar, text="⚙️ Settings", command=self.open_settings_dialog,
                  style='Tab.TButton').pack(side=tk.RIGHT, padx=5)
        
        ttk.Button(toolbar, text="📁 Open Output Folder", command=self.open_redacted_folder,
                  style='Tab.TButton').pack(side=tk.RIGHT, padx=5)
        
        # Main content area
        main_frame = ttk.Frame(redaction_frame)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left panel for page navigation
        left_panel = ttk.Frame(main_frame, width=200)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 5))
        left_panel.pack_propagate(False)
        
        ttk.Label(left_panel, text="Pages", font=('Arial', 12, 'bold')).pack(pady=5)
        
        # Page navigation
        nav_frame = ttk.Frame(left_panel)
        nav_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(nav_frame, text="◀", command=self.prev_page, width=3).pack(side=tk.LEFT)
        self.page_label = ttk.Label(nav_frame, text="0/0", font=('Arial', 10))
        self.page_label.pack(side=tk.LEFT, expand=True)
        ttk.Button(nav_frame, text="▶", command=self.next_page, width=3).pack(side=tk.RIGHT)
        
        # Page thumbnails frame
        self.thumbnails_frame = ttk.Frame(left_panel)
        self.thumbnails_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # Canvas for PDF display
        canvas_frame = ttk.Frame(main_frame)
        canvas_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Create scrollable canvas
        self.canvas = tk.Canvas(canvas_frame, bg="white", highlightthickness=1,
                               highlightbackground="#cccccc")
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scrollbar = ttk.Scrollbar(canvas_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        
        self.canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack scrollbars and canvas
        v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        h_scrollbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # Bind canvas resize event for fit-to-screen
        self.canvas.bind('<Configure>', self.on_canvas_configure)
        
        # Bind mouse events for redaction
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release)
        self.canvas.bind("<Button-2>", self.on_right_click)  # Right click (macOS)
        self.canvas.bind("<Button-3>", self.on_right_click)  # Right click (Windows/Linux)
    
    def _create_encryption_tab(self):
        debug("Creating encryption tab")
        """Create the PDF encryption tab"""
        encryption_frame = ttk.Frame(self.notebook)
        self.notebook.add(encryption_frame, text="Batch Encryption")
        
        # Create a main scrollable frame that fills the entire tab
        main_canvas = tk.Canvas(encryption_frame, bg="#f0f0f0", highlightthickness=0)
        main_scrollbar = ttk.Scrollbar(encryption_frame, orient="vertical", command=main_canvas.yview)
        scrollable_frame = ttk.Frame(main_canvas)
        
        # Configure scrolling
        scrollable_frame.bind(
            "<Configure>",
            lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        )
        
        # Create window that expands to full width
        canvas_window = main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        
        # Make the scrollable frame expand to canvas width
        def configure_scroll_region(event):
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
            # Make the frame fill the canvas width
            canvas_width = event.width
            main_canvas.itemconfig(canvas_window, width=canvas_width)
        
        main_canvas.bind('<Configure>', configure_scroll_region)
        main_canvas.configure(yscrollcommand=main_scrollbar.set)
        
        # Title and Settings button in one frame
        title_frame = ttk.Frame(scrollable_frame)
        title_frame.pack(fill=tk.X, padx=20, pady=20)
        
        title_label = ttk.Label(title_frame, text="Batch PDF Encryption", 
                               font=('Arial', 16, 'bold'))
        title_label.pack(side=tk.LEFT)
        
        ttk.Button(title_frame, text="⚙️ Settings", command=self.open_settings_dialog,
                  style='Tab.TButton').pack(side=tk.RIGHT)
        
        # Initialize output directory variable for encryption
        self.output_dir_var = tk.StringVar(value=self.encrypted_pdf_path)
        
        # File selection frame
        file_frame = ttk.LabelFrame(scrollable_frame, text="Select PDF Files", padding=15)
        file_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Buttons for file selection
        button_frame = ttk.Frame(file_frame)
        button_frame.pack(fill=tk.X, pady=5)
        
        ttk.Button(button_frame, text="Add PDF Files", command=self.add_pdf_files,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Add Folder", command=self.add_pdf_folder,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="Clear List", command=self.clear_file_list,
                  style='Tab.TButton').pack(side=tk.LEFT, padx=5)
        
        # File list
        list_frame = ttk.Frame(file_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Treeview for file list
        columns = ('File', 'Status')
        self.file_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=10)
        
        self.file_tree.heading('File', text='PDF File Path')
        self.file_tree.heading('Status', text='Status')
        
        self.file_tree.column('File', width=600)
        self.file_tree.column('Status', width=120)
        
        # Scrollbar for treeview
        tree_scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_tree.yview)
        self.file_tree.configure(yscrollcommand=tree_scroll.set)
        
        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        tree_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Encryption button section - more prominent
        encrypt_section = ttk.LabelFrame(scrollable_frame, text="🔐 Start Encryption", padding=15)
        encrypt_section.pack(fill=tk.X, padx=20, pady=15)
        
        encrypt_button_frame = ttk.Frame(encrypt_section)
        encrypt_button_frame.pack(fill=tk.X, pady=5)
        
        # Make the encrypt button more prominent
        self.encrypt_button = ttk.Button(encrypt_button_frame, text="🔒 ENCRYPT ALL PDFs",
                                        command=self.start_encryption,
                                        style='Action.TButton')
        self.encrypt_button.pack(side=tk.LEFT, padx=10)
        
        # Add file count label with better styling
        self.file_count_label = ttk.Label(encrypt_button_frame, text="No files selected", 
                                         font=('Arial', 10, 'bold'), foreground="red")
        self.file_count_label.pack(side=tk.LEFT, padx=20)
        
        # Add open folder button
        ttk.Button(encrypt_button_frame, text="📁 Open Output Folder", 
                  command=self.open_encrypted_folder,
                  style='Tab.TButton').pack(side=tk.RIGHT, padx=10)
        
        # Progress section
        progress_section = ttk.Frame(encrypt_section)
        progress_section.pack(fill=tk.X, pady=10)
        
        ttk.Label(progress_section, text="Progress:", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_section, variable=self.progress_var,
                                           maximum=100, length=300)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)
        
        self.status_label = ttk.Label(progress_section, text="Ready", font=('Arial', 9))
        self.status_label.pack(side=tk.RIGHT, padx=5)
        
        # Password configuration frame
        password_frame = ttk.LabelFrame(scrollable_frame, text="Password Configuration", padding=15)
        password_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # User password (viewing)
        user_frame = ttk.Frame(password_frame)
        user_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(user_frame, text="User Password (Viewing):", width=25).pack(side=tk.LEFT)
        self.user_password_var = tk.StringVar()
        user_entry = ttk.Entry(user_frame, textvariable=self.user_password_var, 
                              width=30)
        user_entry.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # Owner password (permissions)
        owner_frame = ttk.Frame(password_frame)
        owner_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(owner_frame, text="Owner Password (Permissions):", width=25).pack(side=tk.LEFT)
        self.owner_password_var = tk.StringVar(value=self.permanent_owner_password)
        owner_entry = ttk.Entry(owner_frame, textvariable=self.owner_password_var,
                               width=30)
        owner_entry.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # Permission settings - COMMENTED OUT (Hidden from GUI)
        # All permissions are disabled by default for maximum security
        # Users will only be able to view encrypted PDFs, not print/copy/edit/annotate
        
        # Permission variables - All default to False for maximum security
        # When disabled (unchecked), these actions will be blocked in the encrypted PDF
        self.print_allowed = tk.BooleanVar(value=False)      # Blocks printing when disabled
        self.modify_allowed = tk.BooleanVar(value=False)     # Blocks content editing when disabled
        self.copy_allowed = tk.BooleanVar(value=False)       # Blocks text/image copying when disabled
        self.annotate_allowed = tk.BooleanVar(value=False)   # Blocks annotations/comments when disabled
        
        # GUI components are commented out - permissions section is hidden from user
        # permissions_frame = ttk.LabelFrame(scrollable_frame, text="Permissions (All Disabled by Default for Maximum Security)", padding=15)
        # permissions_frame.pack(fill=tk.X, padx=20, pady=10)
        #
        # # Printing permission: Controls whether users can print the PDF
        # ttk.Checkbutton(permissions_frame, text="Allow Printing (Enable to allow users to print the document)", 
        #                variable=self.print_allowed).pack(anchor=tk.W, pady=2)
        #
        # # Content modification permission: Controls document editing capabilities
        # ttk.Checkbutton(permissions_frame, text="Allow Content Modification (Enable to allow text/page editing)",
        #                variable=self.modify_allowed).pack(anchor=tk.W, pady=2)
        #
        # # Content copying permission: Controls text and image selection/copying
        # ttk.Checkbutton(permissions_frame, text="Allow Content Copying (Enable to allow text/image copying)",
        #                variable=self.copy_allowed).pack(anchor=tk.W, pady=2)
        #
        # # Annotation permission: Controls adding comments, highlights, notes
        # ttk.Checkbutton(permissions_frame, text="Allow Annotations (Enable to allow comments and highlights)",
        #                variable=self.annotate_allowed).pack(anchor=tk.W, pady=2)
        
        # Pack the scrollable canvas and scrollbar to fill the entire tab
        main_canvas.pack(side="left", fill="both", expand=True)
        main_scrollbar.pack(side="right", fill="y")
        
        # Initialize the file count display
        self.update_file_count()
    
    def open_pdf(self):
        debug("Open PDF called")
        """Open a PDF file for redaction with comprehensive validation"""
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                # Close any existing document
                if self.pdf_document:
                    self.pdf_document.close()
                
                # Validate file exists and is readable
                if not os.path.exists(file_path):
                    messagebox.showerror("Error", "Selected file does not exist.")
                    return
                
                if not os.access(file_path, os.R_OK):
                    messagebox.showerror("Error", "Cannot read the selected file. Check file permissions.")
                    return
                
                # Check file size (basic corruption check)
                file_size = os.path.getsize(file_path)
                if file_size < 100:  # PDF files should be at least 100 bytes
                    messagebox.showerror("Error", "Selected file appears to be corrupt (file too small).")
                    return
                
                # Attempt to open the PDF with detailed error handling
                try:
                    self.pdf_document = fitz.open(file_path)
                except Exception as open_error:
                    error_msg = str(open_error).lower()
                    
                    if "password" in error_msg or "encrypted" in error_msg:
                        messagebox.showerror("Encrypted PDF Detected", 
                                           "This PDF is already encrypted/password-protected.\n\n" +
                                           "Please decrypt the PDF first before using the redaction tool.\n" +
                                           "You can use the encryption tab to create new encrypted PDFs.")
                    elif "damaged" in error_msg or "corrupt" in error_msg or "invalid" in error_msg:
                        messagebox.showerror("Corrupt PDF File", 
                                           "The selected PDF file appears to be corrupt or damaged.\n\n" +
                                           "Please try with a different PDF file or repair the current file.")
                    elif "not a pdf" in error_msg or "format" in error_msg:
                        messagebox.showerror("Invalid File Format", 
                                           "The selected file is not a valid PDF.\n\n" +
                                           "Please select a proper PDF file.")
                    else:
                        messagebox.showerror("PDF Loading Error", 
                                           f"Failed to open PDF file:\n\n{str(open_error)}\n\n" +
                                           "Please check if the file is a valid, unencrypted PDF.")
                    return
                
                # Validate PDF structure and content
                try:
                    # Check if PDF has pages
                    if len(self.pdf_document) == 0:
                        self.pdf_document.close()
                        messagebox.showerror("Invalid PDF", "The PDF file contains no pages.")
                        return
                    
                    # Test access to first page to ensure PDF integrity
                    test_page = self.pdf_document[0]
                    test_rect = test_page.rect
                    
                    # Check for reasonable page dimensions
                    if test_rect.width <= 0 or test_rect.height <= 0:
                        self.pdf_document.close()
                        messagebox.showerror("Invalid PDF", "PDF contains invalid page dimensions.")
                        return
                    
                    # Try to render a small portion to test integrity
                    try:
                        test_matrix = fitz.Matrix(0.1, 0.1)  # Very small scale for testing
                        test_pix = test_page.get_pixmap(matrix=test_matrix)
                        test_pix = None  # Clean up
                    except Exception:
                        self.pdf_document.close()
                        messagebox.showerror("Corrupt PDF", "PDF file is corrupt and cannot be rendered.")
                        return
                    
                except Exception as validation_error:
                    if self.pdf_document:
                        self.pdf_document.close()
                    messagebox.showerror("PDF Validation Error", 
                                       f"PDF structure validation failed:\n\n{str(validation_error)}")
                    return
                
                # If we get here, the PDF is valid
                self.current_pdf_path = file_path
                self.current_page = 0
                self.redaction_areas = []
                
                self.update_page_display()
                self.create_thumbnails()
                
                # If fit-to-screen is selected, apply it after loading
                if self.zoom_var.get() == "Fit to Screen":
                    self.canvas.after(100, self.fit_to_screen)  # Delay to ensure canvas is rendered
                
                messagebox.showinfo("Loaded", f"{len(self.pdf_document)} page(s)\n{os.path.basename(file_path)}")
                
            except Exception as e:
                # Catch any other unexpected errors
                if hasattr(self, 'pdf_document') and self.pdf_document:
                    try:
                        self.pdf_document.close()
                    except:
                        pass
                messagebox.showerror("Unexpected Error", f"An unexpected error occurred while opening the PDF:\n\n{str(e)}")
                print(f"Unexpected error in open_pdf: {e}")
    
    def update_page_display(self):
        """Update the current page display"""
        if not self.pdf_document:
            return
            
        try:
            # Clear coordinate transformation cache
            self._clear_coordinate_cache()
            
            # Get current page
            page = self.pdf_document[self.current_page]
            
            # Update page label
            self.page_label.config(text=f"{self.current_page + 1}/{len(self.pdf_document)}")
            
            # Render page to image
            mat = fitz.Matrix(self.zoom_level, self.zoom_level)
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("ppm")
            
            # Convert to PIL Image and then to PhotoImage
            pil_image = Image.open(io.BytesIO(img_data))
            self.page_image = ImageTk.PhotoImage(pil_image)
            
            # Store image dimensions for coordinate calculations
            self.image_width = pix.width
            self.image_height = pix.height
            
            # Clear canvas and display image at origin
            self.canvas.delete("all")
            self.canvas.create_image(0, 0, anchor=tk.NW, image=self.page_image, tags="pdf_image")
            
            # Update canvas scroll region
            self.canvas.configure(scrollregion=(0, 0, self.image_width, self.image_height))
            
            # Redraw redaction areas
            self.draw_redaction_areas()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to display page: {str(e)}")
    
    def create_thumbnails(self):
        """Create thumbnails for all pages with performance optimization"""
        if not self.pdf_document:
            return
            
        # Clear existing thumbnails
        for widget in self.thumbnails_frame.winfo_children():
            widget.destroy()
        
        # Create scrollable frame for thumbnails
        canvas = tk.Canvas(self.thumbnails_frame, width=180)
        scrollbar = ttk.Scrollbar(self.thumbnails_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Generate thumbnails with error handling and performance optimization
        max_thumbnails = min(20, len(self.pdf_document))  # Limit for performance
        
        for i in range(max_thumbnails):
            try:
                page = self.pdf_document[i]
                mat = fitz.Matrix(0.25, 0.25)  # Smaller scale for faster generation
                pix = page.get_pixmap(matrix=mat)
                img_data = pix.tobytes("ppm")
                
                pil_image = Image.open(io.BytesIO(img_data))
                thumbnail = ImageTk.PhotoImage(pil_image)
                
                # Create thumbnail button
                thumb_frame = ttk.Frame(scrollable_frame)
                thumb_frame.pack(pady=2, padx=5, fill=tk.X)
                
                thumb_button = tk.Label(thumb_frame, image=thumbnail, 
                                       relief=tk.RAISED, borderwidth=1)
                thumb_button.image = thumbnail  # Keep a reference
                thumb_button.pack()
                
                # Add page number label
                ttk.Label(thumb_frame, text=f"Page {i+1}", 
                         font=('Arial', 8)).pack()
                
                # Bind click event
                thumb_button.bind("<Button-1>", 
                                lambda e, page_num=i: self.goto_page(page_num))
                
            except Exception as e:
                print(f"Error creating thumbnail for page {i+1}: {e}")
                # Create placeholder for failed thumbnails
                thumb_frame = ttk.Frame(scrollable_frame)
                thumb_frame.pack(pady=2, padx=5, fill=tk.X)
                ttk.Label(thumb_frame, text=f"Page {i+1}\n(Preview Error)", 
                         font=('Arial', 8)).pack()
        
        # Show message if too many pages
        if len(self.pdf_document) > max_thumbnails:
            ttk.Label(scrollable_frame, text=f"... and {len(self.pdf_document) - max_thumbnails} more pages", 
                     font=('Arial', 8, 'italic'), foreground='gray').pack(pady=10)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def goto_page(self, page_num):
        """Go to specific page"""
        if 0 <= page_num < len(self.pdf_document):
            self.current_page = page_num
            self.update_page_display()
    
    def prev_page(self):
        """Go to previous page"""
        if self.current_page > 0:
            self.current_page -= 1
            self.update_page_display()
    
    def next_page(self):
        """Go to next page"""
        if self.current_page < len(self.pdf_document) - 1:
            self.current_page += 1
            self.update_page_display()
    
    def on_zoom_change(self, event=None):
        debug(f"Zoom changed to {self.zoom_var.get()}")
        """Handle zoom level change"""
        zoom_text = self.zoom_var.get()
        if zoom_text == "Fit to Screen":
            self.fit_to_screen()
        else:
            self.zoom_level = float(zoom_text.replace('%', '')) / 100.0
            self.update_page_display()
    
    def toggle_redaction(self):
        debug("Toggle redaction called")
        """Toggle redaction mode"""
        self.is_redacting = not self.is_redacting
        if self.is_redacting:
            self.redact_button.config(text="Disable Redaction", style='Tab.TButton')
            self.canvas.config(cursor="crosshair", highlightbackground="red", highlightthickness=2)
            # Add instruction label
            if hasattr(self, 'instruction_label'):
                self.instruction_label.destroy()
            self.instruction_label = tk.Label(self.canvas, 
                                            text="Click and drag to mark areas for redaction",
                                            bg="yellow", fg="red", font=('Arial', 10, 'bold'))
            self.instruction_label.place(x=10, y=10)
        else:
            self.redact_button.config(text="Enable Redaction", style='Action.TButton')
            self.canvas.config(cursor="", highlightbackground="#cccccc", highlightthickness=1)
            # Remove instruction label
            if hasattr(self, 'instruction_label'):
                self.instruction_label.destroy()
    
    def on_canvas_click(self, event):
        """Handle canvas click for redaction"""
        if self.is_redacting and self.pdf_document:
            self.start_x = self.canvas.canvasx(event.x)
            self.start_y = self.canvas.canvasy(event.y)
    
    def on_canvas_drag(self, event):
        """Handle canvas drag for redaction"""
        if self.is_redacting and self.start_x is not None:
            current_x = self.canvas.canvasx(event.x)
            current_y = self.canvas.canvasy(event.y)
            
            # Remove previous temporary rectangle
            self.canvas.delete("temp_redaction")
            
            # Draw temporary rectangle
            self.canvas.create_rectangle(
                self.start_x, self.start_y, current_x, current_y,
                outline="red", fill="red", stipple="gray50",
                tags="temp_redaction"
            )
    
    def on_canvas_release(self, event):
        """Handle canvas release for redaction"""
        if self.is_redacting and self.start_x is not None:
            end_x = self.canvas.canvasx(event.x)
            end_y = self.canvas.canvasy(event.y)
            
            # Convert canvas coordinates to PDF coordinates
            pdf_rect = self.canvas_to_pdf_coords(self.start_x, self.start_y, end_x, end_y)
            
            # Debug coordinate transformation
            if pdf_rect:
                self.debug_coordinates(self.start_x, self.start_y, pdf_rect.x0, pdf_rect.y0)
            
            if pdf_rect and abs(pdf_rect.width) > 5 and abs(pdf_rect.height) > 5:  # Minimum size check
                # Add redaction area (only store PDF coordinates)
                self.redaction_areas.append({
                    'page': self.current_page,
                    'rect': pdf_rect
                })
                
                # Remove temporary rectangle
                self.canvas.delete("temp_redaction")
                
                # Draw permanent redaction rectangle
                self.draw_redaction_areas()
                
                print(f"Added redaction: {pdf_rect}")
            else:
                # Remove temporary rectangle if too small
                self.canvas.delete("temp_redaction")
            
            self.start_x = None
            self.start_y = None
    
    def on_right_click(self, event):
        """Handle right-click to remove redaction"""
        if not self.pdf_document:
            return
            
        click_x = self.canvas.canvasx(event.x)
        click_y = self.canvas.canvasy(event.y)
        
        # Convert click position to PDF coordinates using the same method
        page = self.pdf_document[self.current_page]
        page_rect = page.rect
        
        if not hasattr(self, 'image_width') or not hasattr(self, 'image_height'):
            return
            
        scale_x = page_rect.width / self.image_width
        scale_y = page_rect.height / self.image_height
        
        pdf_click_x = click_x * scale_x
        pdf_click_y = click_y * scale_y
        
        # Find redaction containing this point
        for i, redaction in enumerate(self.redaction_areas):
            if redaction['page'] == self.current_page:
                rect = redaction['rect']
                if (rect.x0 <= pdf_click_x <= rect.x1 and 
                    rect.y0 <= pdf_click_y <= rect.y1):
                    # Remove this redaction
                    self.redaction_areas.pop(i)
                    self.draw_redaction_areas()
                    break
    
    def canvas_to_pdf_coords(self, x1, y1, x2, y2):
        """Convert canvas coordinates to PDF coordinates with precise alignment"""
        if not self.pdf_document:
            return None
        
        # Use cached scaling factors for performance
        if not hasattr(self, '_cached_scale_x') or not hasattr(self, '_cached_scale_y'):
            page = self.pdf_document[self.current_page]
            page_rect = page.rect
            
            if not hasattr(self, 'image_width') or not hasattr(self, 'image_height'):
                return None
            
            self._cached_scale_x = page_rect.width / self.image_width
            self._cached_scale_y = page_rect.height / self.image_height
        
        # Apply cached scaling
        pdf_x1 = x1 * self._cached_scale_x
        pdf_y1 = y1 * self._cached_scale_y
        pdf_x2 = x2 * self._cached_scale_x
        pdf_y2 = y2 * self._cached_scale_y
        
        return fitz.Rect(min(pdf_x1, pdf_x2), min(pdf_y1, pdf_y2),
                        max(pdf_x1, pdf_x2), max(pdf_y1, pdf_y2))
    
    def pdf_to_canvas_coords(self, pdf_rect):
        """Convert PDF coordinates back to canvas coordinates for display"""
        if not self.pdf_document:
            return None
        
        # Use cached scaling factors for performance
        if not hasattr(self, '_cached_canvas_scale_x') or not hasattr(self, '_cached_canvas_scale_y'):
            page = self.pdf_document[self.current_page]
            page_rect = page.rect
            
            if not hasattr(self, 'image_width') or not hasattr(self, 'image_height'):
                return None
            
            self._cached_canvas_scale_x = self.image_width / page_rect.width
            self._cached_canvas_scale_y = self.image_height / page_rect.height
        
        # Apply cached scaling
        canvas_x1 = pdf_rect.x0 * self._cached_canvas_scale_x
        canvas_y1 = pdf_rect.y0 * self._cached_canvas_scale_y
        canvas_x2 = pdf_rect.x1 * self._cached_canvas_scale_x
        canvas_y2 = pdf_rect.y1 * self._cached_canvas_scale_y
        
        return (canvas_x1, canvas_y1, canvas_x2, canvas_y2)
    
    def _clear_coordinate_cache(self):
        """Clear cached coordinate transformation factors when page/zoom changes"""
        for attr in ['_cached_scale_x', '_cached_scale_y', '_cached_canvas_scale_x', '_cached_canvas_scale_y']:
            if hasattr(self, attr):
                delattr(self, attr)
    
    def draw_redaction_areas(self):
        """Draw all redaction areas on the current page with precise alignment"""
        # Remove existing redaction rectangles
        self.canvas.delete("redaction")
        
        # Draw redaction areas for current page
        for redaction in self.redaction_areas:
            if redaction['page'] == self.current_page:
                # Convert PDF coordinates back to canvas coordinates for current zoom level
                canvas_coords = self.pdf_to_canvas_coords(redaction['rect'])
                if canvas_coords:
                    self.canvas.create_rectangle(
                        canvas_coords[0], canvas_coords[1], canvas_coords[2], canvas_coords[3],
                        outline="red", fill="red", stipple="gray50",
                        tags="redaction"
                    )
    
    def clear_redactions(self):
        debug("Clear redactions called")
        """Clear all redaction areas"""
        self.redaction_areas = []
        self.canvas.delete("redaction")
        self.canvas.delete("temp_redaction")
    
    def undo_last_redaction(self):
        debug("Undo last redaction called")
        """Undo the last redaction that was added"""
        if not self.redaction_areas:
            return  # No redactions to undo
        
        # Remove the last redaction
        self.redaction_areas.pop()
        
        # Redraw all remaining redaction areas
        self.draw_redaction_areas()
        
        # Show feedback if no redactions remain
        if not self.redaction_areas:
            # Briefly show a message on canvas
            if hasattr(self, 'undo_feedback_label'):
                self.undo_feedback_label.destroy()
            self.undo_feedback_label = tk.Label(self.canvas, 
                                              text="All redactions removed",
                                              bg="lightgreen", fg="darkgreen", 
                                              font=('Arial', 10, 'bold'))
            self.undo_feedback_label.place(x=10, y=50)
            # Remove the feedback after 2 seconds
            self.canvas.after(2000, lambda: (
                self.undo_feedback_label.destroy() if hasattr(self, 'undo_feedback_label') else None
            ))
    
    def save_redacted_pdf(self):
        debug("Save redacted PDF called")
        """Save the PDF with redactions applied - Automatic method selection with fallback"""
        if not self.pdf_document or not self.redaction_areas:
            messagebox.showwarning("Warning", "No PDF loaded or redactions to apply")
            return
        
        # Use the configured redacted PDF path
        default_dir = self.redacted_pdf_path
        
        # Suggest a filename based on the original PDF
        original_name = os.path.splitext(os.path.basename(self.current_pdf_path))[0]
        suggested_filename = f"{original_name}_Redacted.pdf"
        
        # Auto-generate the output path without asking user
        output_path = os.path.join(default_dir, suggested_filename)
        
        # Ensure we don't overwrite existing files by adding a number suffix if needed
        counter = 1
        base_path = output_path
        while os.path.exists(output_path):
            name_part = os.path.splitext(base_path)[0]
            output_path = f"{name_part}_{counter}.pdf"
            counter += 1
        
        # Detect if PDF is e-signed or has digital signatures
        has_signatures = self.detect_signatures()
        debug(f"Digital signatures detected: {has_signatures}")
        
        # Automatic method selection with intelligent fallback
        success = False
        method_used = None
        
        try:
            # Try methods in order of file size efficiency: Rebuild -> Advanced -> Standard
            debug("Attempting Rebuild redaction method...")
            self.try_rebuild_redaction(output_path)
            # Rebuild method doesn't return success, check if file exists
            if os.path.exists(output_path):
                success = True
                method_used = "Rebuild"
                debug("Rebuild method successful")
            else:
                debug("Rebuild method failed, trying Advanced method...")
                success = self.try_advanced_redaction(output_path, has_signatures)
                if success:
                    method_used = "Advanced"
                    debug("Advanced method successful")
                else:
                    debug("Advanced method failed, trying Standard method...")
                    success = self.try_standard_redaction(output_path)
                    if success:
                        method_used = "Standard"
                        debug("Standard method successful")
                    else:
                        debug("All methods failed")
            
            if success:
                messagebox.showinfo("Success", 
                    f"PDF redacted successfully using {method_used} method!\n\n"
                    f"File saved: {os.path.basename(output_path)}\n"
                    f"Redacted {len(self.redaction_areas)} area(s)")
                debug(f"Redaction completed successfully using {method_used} method")
            else:
                messagebox.showerror("Failed", 
                    "All redaction methods failed. Please check your PDF and try again.")
                debug("All redaction methods failed")
                
        except Exception as e:
            debug(f"Exception in save_redacted_pdf: {e}")
            messagebox.showerror("Error", f"Failed to save redacted PDF: {str(e)}")

    def detect_signatures(self):
        """Detect if PDF contains digital signatures or e-signatures - optimized version"""
        try:
            # Quick metadata check first (faster)
            metadata = self.pdf_document.metadata
            if metadata:
                sig_indicators = ['signature', 'signed', 'digital', 'certificate', 'esign']
                metadata_str = str(metadata).lower()
                for indicator in sig_indicators:
                    if indicator in metadata_str:
                        return True
            
            # Check for signature fields and annotations (more thorough)
            for page_num in range(min(3, len(self.pdf_document))):  # Check first 3 pages only for performance
                page = self.pdf_document[page_num]
                
                # Check for signature widgets
                for widget in page.widgets():
                    if widget.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE:
                        return True
                
                # Check for signature annotations
                for annot in page.annots():
                    if hasattr(annot, 'type') and len(annot.type) > 1 and annot.type[1] == 'Sig':
                        return True
                        
            return False
        except Exception as e:
            print(f"Signature detection error: {e}")
            return True  # Assume signed if detection fails (safer)
    
    def try_standard_redaction(self, output_path):
        """Try standard PyMuPDF redaction method"""
        debug("Starting try_standard_redaction")
        redacted_doc = None
        try:
            # Create a copy of the document
            debug("Creating document copy")
            redacted_doc = fitz.open(self.current_pdf_path)
            
            # Apply redactions with error checking
            failed_redactions = []
            debug(f"Applying {len(self.redaction_areas)} redactions")
            for i, redaction in enumerate(self.redaction_areas):
                try:
                    debug(f"Processing redaction {i+1}: page {redaction['page']}, rect {redaction['rect']}")
                    page = redacted_doc[redaction['page']]
                    
                    # Add redaction annotation
                    redact_annot = page.add_redact_annot(redaction['rect'])
                    if redact_annot is None:
                        debug(f"Failed to create redaction annotation for redaction {i+1}")
                        raise Exception(f"Failed to create redaction annotation")
                    
                    redact_annot.set_colors(fill=[0, 0, 0])  # Black fill
                    
                    # Critical: Ensure update() succeeds
                    redact_annot.update()
                    debug(f"Successfully added redaction annotation {i+1}")
                    
                except Exception as redaction_error:
                    debug(f"Error applying redaction {i+1}: {redaction_error}")
                    failed_redactions.append(f"Area {i+1} on page {redaction['page']+1}: {str(redaction_error)}")
                    print(f"Error applying redaction {i+1}: {redaction_error}")
            
            # If any redactions failed, return false to try next method
            if failed_redactions:
                debug(f"Some redactions failed: {failed_redactions}")
                redacted_doc.close()
                return False
            
            # Apply all redactions and check for errors
            apply_failures = []
            pages_with_redactions = set(r['page'] for r in self.redaction_areas)
            debug(f"Applying redactions to pages: {pages_with_redactions}")
            
            for page_num in pages_with_redactions:
                try:
                    debug(f"Applying redactions to page {page_num+1}")
                    page = redacted_doc[page_num]
                    result = page.apply_redactions()
                    debug(f"apply_redactions() result for page {page_num+1}: {result}")
                    # Note: apply_redactions() returns True on success, False on failure
                    if result is False:
                        debug(f"apply_redactions failed for page {page_num+1}")
                        apply_failures.append(f"Page {page_num+1}")
                except Exception as apply_error:
                    debug(f"Exception during apply_redactions for page {page_num+1}: {apply_error}")
                    apply_failures.append(f"Page {page_num+1}: {str(apply_error)}")
            
            # If apply_redactions failed, return false to try next method
            if apply_failures:
                debug(f"Apply redactions failed: {apply_failures}")
                redacted_doc.close()
                return False
            
            # Verification: Check if text still exists in redacted areas
            verification_failures = []
            debug("Starting verification of redacted areas")
            for i, redaction in enumerate(self.redaction_areas):
                try:
                    page = redacted_doc[redaction['page']]
                    remaining_text = page.get_text("text", clip=redaction['rect']).strip()
                    debug(f"Verification redaction {i+1}: {len(remaining_text)} characters remain")
                    
                    # If significant text remains, redaction likely failed
                    if len(remaining_text) > 5:
                        debug(f"Too much text remains in redaction {i+1}: '{remaining_text[:50]}...'")
                        verification_failures.append(f"Area {i+1} on page {redaction['page']+1}: {len(remaining_text)} chars remain")
                except Exception as verify_error:
                    debug(f"Verification error for redaction {i+1}: {verify_error}")
                    # If we can't extract text, assume redaction worked
                    pass
            
            # If verification failed, return false to try next method
            if verification_failures:
                debug(f"Verification failed: {verification_failures}")
                redacted_doc.close()
                return False
            
            # Save the redacted document with quality-based compression
            debug("Saving redacted document with quality-based compression")
            # Get compression settings based on quality selection
            quality_scale = self.get_selected_quality_scale()
            debug(f"Using quality scale: {quality_scale}")
            
            # Apply compression settings based on quality level
            save_options = {
                'deflate': True,  # Enable compression
                'clean': True,    # Clean up unused objects
            }
            
            # For lower quality settings, enable more aggressive compression
            if quality_scale <= 1.0:  # Most Storage Efficient
                save_options['garbage'] = 4  # Most aggressive cleanup
                # Note: linear=True removed as it's no longer supported in newer PyMuPDF
                debug("Using most storage efficient settings (without linearization)")
            elif quality_scale <= 2.0:  # Balanced
                save_options['garbage'] = 3  # Good cleanup
                # Note: linear=True removed as it's no longer supported in newer PyMuPDF
                debug("Using balanced settings (without linearization)")
            else:  # High Quality and Best Resolution
                save_options['garbage'] = 2  # Light cleanup to preserve quality
                debug("Using high quality settings")
            
            debug(f"Saving to: {output_path}")
            debug(f"Save options: {save_options}")
            redacted_doc.save(output_path, **save_options)
            redacted_doc.close()
            
            # Success message - concise and professional
            total_redactions = len(self.redaction_areas)
            total_pages = len(pages_with_redactions)
            debug(f"Standard redaction completed successfully: {total_redactions} redactions on {total_pages} pages")
            # Removed messagebox - let main method handle success message
            return True
            
        except Exception as e:
            # Clean up resources
            debug(f"Exception in try_standard_redaction: {e}")
            print(f"Standard redaction error: {e}")
            if redacted_doc:
                try:
                    redacted_doc.close()
                except Exception as close_error:
                    debug(f"Error closing document: {close_error}")
                    pass
            return False
    
    def get_optimal_resolution(self, page):
        """Determine optimal resolution based on page content"""
        try:
            # Analyze page content to determine appropriate resolution
            text_dict = page.get_text("dict")
            min_font_size = float('inf')
            has_images = False
            
            # Check for small fonts and images
            for block in text_dict.get("blocks", []):
                if "lines" in block:
                    for line in block["lines"]:
                        for span in line.get("spans", []):
                            font_size = span.get("size", 12)
                            min_font_size = min(min_font_size, font_size)
                elif "image" in block:
                    has_images = True
            
            # Determine resolution based on content
            if min_font_size < 8:  # Very small text
                return 2.0  # 144 DPI for clarity
            elif min_font_size < 10 or has_images:  # Small text or images
                return 1.8  # 130 DPI for good quality
            else:  # Regular text
                return 1.5  # 108 DPI for efficiency
                
        except Exception:
            return 1.5  # Default safe resolution
    
    def try_advanced_redaction(self, output_path, has_signatures):
        debug("Trying advanced redaction")
        """Try advanced redaction method for e-signed or protected PDFs"""
        try:
            debug("Creating new document for reconstruction")
            # Create new document for reconstruction
            new_doc = fitz.open()
            
            # Process each page
            debug(f"Processing {len(self.pdf_document)} pages")
            for page_num in range(len(self.pdf_document)):
                debug(f"Processing page {page_num + 1}")
                # Get original page
                orig_page = self.pdf_document[page_num]
                
                # Use quality-based resolution and JPEG compression
                scale = self.get_selected_quality_scale()
                debug(f"Using scale {scale} for page {page_num + 1}")
                mat = fitz.Matrix(scale, scale)
                pix = orig_page.get_pixmap(matrix=mat)
                
                # Apply quality-based JPEG compression
                jpg_quality = self.get_jpeg_quality_for_scale(scale)
                debug(f"Using JPEG quality {jpg_quality}% for page {page_num + 1}")
                img_data = pix.tobytes("jpeg", jpg_quality=jpg_quality)
                
                # Create new page in output document
                debug(f"Creating new page {page_num + 1} with dimensions {orig_page.rect.width}x{orig_page.rect.height}")
                new_page = new_doc.new_page(width=orig_page.rect.width, height=orig_page.rect.height)
                
                # Insert the image
                img_rect = new_page.rect
                new_page.insert_image(img_rect, stream=img_data)
                debug(f"Inserted image for page {page_num + 1}")
                
                # Apply black rectangles over redaction areas
                page_redactions = [r for r in self.redaction_areas if r['page'] == page_num]
                debug(f"Applying {len(page_redactions)} redactions to page {page_num + 1}")
                for i, redaction in enumerate(page_redactions):
                    debug(f"Drawing redaction {i+1} on page {page_num + 1}: {redaction['rect']}")
                    # Draw solid black rectangle
                    new_page.draw_rect(redaction['rect'], color=(0, 0, 0), fill=(0, 0, 0), width=0)
            
            # Save the new document with compression
            debug(f"Saving advanced redaction to: {output_path}")
            new_doc.save(output_path, deflate=True, clean=True)
            new_doc.close()
            debug("Advanced redaction document saved and closed")
            
            # Verify redaction worked by checking text extraction
            debug("Starting verification of advanced redaction")
            verification_doc = fitz.open(output_path)
            verification_failures = []
            
            for i, redaction in enumerate(self.redaction_areas):
                try:
                    page = verification_doc[redaction['page']]
                    remaining_text = page.get_text("text", clip=redaction['rect']).strip()
                    debug(f"Advanced verification redaction {i+1}: {len(remaining_text)} characters remain")
                    
                    # If significant text remains, redaction failed
                    if len(remaining_text) > 5:
                        debug(f"Advanced redaction verification failed for area {i+1}: '{remaining_text[:50]}...'")
                        verification_failures.append(f"Area {i+1} on page {redaction['page']+1}: {len(remaining_text)} chars remain")
                except Exception as verify_error:
                    debug(f"Advanced verification error for redaction {i+1}: {verify_error}")
                    # If we can't extract text, assume redaction worked
                    pass
            
            verification_doc.close();
            
            # If verification failed, try final method
            if verification_failures:
                debug(f"Advanced redaction verification failed: {verification_failures}")
                try:
                    os.remove(output_path)  # Clean up failed attempt
                except Exception as cleanup_error:
                    debug(f"Failed to clean up failed file: {cleanup_error}")
                    pass
                return False
            
            # Success message - simplified for e-signed PDFs
            method_name = "E-signed" if has_signatures else "Advanced"
            total_redactions = len(self.redaction_areas)
            total_pages = len(set(r['page'] for r in self.redaction_areas))
            
            debug(f"Advanced redaction completed successfully: {total_redactions} redactions on {total_pages} pages")
            # Removed messagebox - let main method handle success message
            return True
            
        except Exception as e:
            debug(f"Exception in try_advanced_redaction: {e}")
            print(f"Advanced redaction failed: {e}")
            return False
    
    def try_rebuild_redaction(self, output_path):
        """Last resort: rebuild PDF with maximum security redaction"""
        try:
            # Create completely new document
            new_doc = fitz.open()
            
            # Process each page with maximum security
            for page_num in range(len(self.pdf_document)):
                # Get original page
                orig_page = self.pdf_document[page_num]
                
                # Use moderate resolution to balance quality and file size
                scale = self.get_selected_quality_scale()
                mat = fitz.Matrix(scale, scale)
                pix = orig_page.get_pixmap(matrix=mat)
                
                # Create new page
                new_page = new_doc.new_page(width=orig_page.rect.width, height=orig_page.rect.height)
                
                # Get redactions for this page
                page_redactions = [r for r in self.redaction_areas if r['page'] == page_num]
                
                if page_redactions:
                    # Create PIL image for precise redaction
                    from PIL import Image, ImageDraw
                    import io
                    
                    # Convert pixmap to PIL Image with quality-based JPEG compression
                    jpg_quality = self.get_jpeg_quality_for_scale(scale)
                    img_data = pix.tobytes("jpeg", jpg_quality=jpg_quality)
                    pil_img = Image.open(io.BytesIO(img_data))
                    draw = ImageDraw.Draw(pil_img)
                    
                    # Apply redactions as filled rectangles
                    scale_x = pil_img.width / orig_page.rect.width
                    scale_y = pil_img.height / orig_page.rect.height
                    
                    for redaction in page_redactions:
                        # Scale redaction rectangle to image coordinates
                        x1 = int(redaction['rect'].x0 * scale_x)
                        y1 = int(redaction['rect'].y0 * scale_y)
                        x2 = int(redaction['rect'].x1 * scale_x)
                        y2 = int(redaction['rect'].y1 * scale_y)
                        
                        # Draw solid black rectangle with extra padding for security
                        padding = 5
                        draw.rectangle([x1-padding, y1-padding, x2+padding, y2+padding], fill=(0, 0, 0), outline=(0, 0, 0))
                    
                    # Convert back to bytes with quality-based JPEG compression
                    img_bytes = io.BytesIO()
                    pil_img.save(img_bytes, format='JPEG', quality=jpg_quality, optimize=True)
                    img_data = img_bytes.getvalue()
                else:
                    # No redactions on this page, use quality-based compression
                    jpg_quality = self.get_jpeg_quality_for_scale(scale)
                    img_data = pix.tobytes("jpeg", jpg_quality=jpg_quality)
                
                # Insert the processed image
                new_page.insert_image(new_page.rect, stream=img_data)
            
            # Save with additional security measures
            new_doc.save(output_path, deflate=True, clean=True)
            new_doc.close()
            
            # Final verification
            verification_doc = fitz.open(output_path)
            all_secure = True
            
            for redaction in self.redaction_areas:
                try:
                    page = verification_doc[redaction['page']]
                    remaining_text = page.get_text("text", clip=redaction['rect']).strip()
                    
                    if len(remaining_text) > 2:  # Very strict check
                        all_secure = False
                        break
                except Exception:
                    pass  # Extraction failure is good for security
            
            verification_doc.close();
            
            if not all_secure:
                try:
                    os.remove(output_path)
                except:
                    pass
                messagebox.showerror("Failed", "PDF has advanced protection preventing secure redaction")
                return
            
            # Success message - simplified maximum security
            total_redactions = len(self.redaction_areas)
            total_pages = len(set(r['page'] for r in self.redaction_areas))
            # Removed messagebox - let main method handle success message
            debug(f"Rebuild redaction completed successfully: {total_redactions} redactions on {total_pages} pages")
            
        except Exception as e:
            messagebox.showerror("Error", f"Redaction failed: {str(e)}")
            print(f"Rebuild redaction error: {e}")
    
    def add_pdf_files(self):
        """Add PDF files to the encryption list"""
        files = filedialog.askopenfilenames(
            title="Select PDF Files",
            filetypes=[("PDF files", "*.pdf")]
        )
        
        for file_path in files:
            self.file_tree.insert('', 'end', values=(file_path, 'Ready'))
        
        # Update file count and button state
        self.update_file_count()
    
    def add_pdf_folder(self):
        """Add all PDF files from a folder"""
        folder_path = filedialog.askdirectory(title="Select Folder with PDF Files")
        
        if folder_path:
            pdf_files = list(Path(folder_path).rglob("*.pdf"))
            for pdf_file in pdf_files:
                self.file_tree.insert('', 'end', values=(str(pdf_file), 'Ready'))
        
        # Update file count and button state
        self.update_file_count()
    
    def clear_file_list(self):
        """Clear the file list"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)
        
        # Update file count and button state
        self.update_file_count()
    
    def open_redacted_folder(self):
        debug("Open redacted folder called")
        """Open the redacted PDF output directory in file manager"""
        output_dir = self.redacted_pdf_path
        
        # Create directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Get absolute path
        abs_path = os.path.abspath(output_dir)
        
        try:
            # Open folder based on operating system
            system = platform.system()
            if system == "Darwin":  # macOS
                subprocess.run(["open", abs_path])
            elif system == "Windows":
                subprocess.run(["explorer", abs_path])
            else:  # Linux and others
                subprocess.run(["xdg-open", abs_path])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder: {str(e)}")
            print(f"Redacted folder location: {abs_path}")
    
    def open_encrypted_folder(self):
        debug("Open encrypted folder called")
        """Open the encrypted PDF output directory in file manager"""
        output_dir = self.encrypted_pdf_path
        
        # Create directory if it doesn't exist
        os.makedirs(output_dir, exist_ok=True)
        
        # Get absolute path
        abs_path = os.path.abspath(output_dir)
        
        try:
            # Open folder based on operating system
            system = platform.system()
            if system == "Darwin":  # macOS
                subprocess.run(["open", abs_path])
            elif system == "Windows":
                subprocess.run(["explorer", abs_path])
            else:  # Linux and others
                subprocess.run(["xdg-open", abs_path])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder: {str(e)}")
            print(f"Encrypted folder location: {abs_path}")
    
    def start_encryption(self):
        """Start the batch encryption process"""
        # Validate inputs
        if not self.file_tree.get_children():
            messagebox.showwarning("Warning", "No PDF files selected")
            return
        
        # Validate passwords - both are required
        user_password = self.user_password_var.get()
        owner_password = self.owner_password_var.get()
        
        # Check if both passwords are provided and have actual content (not empty or only whitespace)
        if not user_password or not owner_password or not user_password.strip() or not owner_password.strip():
            messagebox.showwarning("Warning", "Both passwords are required")
            return
        
        # Create output directory if it doesn't exist
        output_dir = self.output_dir_var.get()
        os.makedirs(output_dir, exist_ok=True)
        
        # Store cleaned passwords for use in encryption
        self.current_user_password = user_password
        self.current_owner_password = owner_password
        
        # Start encryption in a separate thread
        self.encrypt_button.config(state='disabled')
        self.status_label.config(text="Encrypting...")
        
        thread = threading.Thread(target=self.encrypt_pdfs_thread)
        thread.daemon = True
        thread.start()
    
    def encrypt_pdfs_thread(self):
        """Encrypt PDFs in a separate thread"""
        try:
            files = []
            for item in self.file_tree.get_children():
                file_path = self.file_tree.item(item)['values'][0]
                files.append((item, file_path))
            
            total_files = len(files)
            
            for i, (item, file_path) in enumerate(files):
                try:
                    # Update status
                    self.root.after(0, lambda: self.file_tree.item(item, values=(file_path, 'Processing')))
                    
                    # Encrypt the PDF
                    self.encrypt_single_pdf(file_path)
                    
                    # Update status
                    self.root.after(0, lambda: self.file_tree.item(item, values=(file_path, 'Completed')))
                    
                except Exception as e:
                    # Show concise error in status
                    error_msg = str(e).split(':')[-1].strip()  # Get last part after colon
                    if len(error_msg) > 30:
                        error_msg = error_msg[:27] + "..."
                    self.root.after(0, lambda: self.file_tree.item(item, values=(file_path, f'Failed: {error_msg}')))
                
                # Update progress
                progress = ((i + 1) / total_files) * 100
                self.root.after(0, lambda p=progress: self.progress_var.set(p))
            
            # Finish
            self.root.after(0, self.encryption_finished)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Batch encryption failed: {str(e)}"))
            self.root.after(0, self.encryption_finished)
    
    def encrypt_single_pdf(self, input_path):
        """Encrypt a single PDF file with enhanced e-signature handling"""
        doc = None
        try:
            # Open and validate PDF
            doc = fitz.open(input_path)
            
            # Validate document structure
            if doc.page_count == 0:
                raise Exception("Empty PDF document")
            
            # Check for e-signatures and handle appropriately
            has_signatures = self.detect_signatures_for_encryption(doc)
            
            # Use the cleaned passwords from start_encryption
            user_password = getattr(self, 'current_user_password', '')
            owner_password = getattr(self, 'current_owner_password', '')
            
            # Validate passwords
            if not user_password or not owner_password:
                raise Exception("Invalid passwords")
            
            # Set permissions based on checkbox states
            permissions = 0  # Most restrictive by default
            
            # Only add permissions if explicitly enabled by user
            if self.print_allowed.get():
                permissions |= fitz.PDF_PERM_PRINT
            if self.modify_allowed.get():
                permissions |= fitz.PDF_PERM_MODIFY
            if self.copy_allowed.get():
                permissions |= fitz.PDF_PERM_COPY
            if self.annotate_allowed.get():
                permissions |= fitz.PDF_PERM_ANNOTATE
            
            # Create output filename
            input_filename = Path(input_path).name
            name_without_ext = os.path.splitext(input_filename)[0]
            suffix = "_Encrypted_ESigned" if has_signatures else "_Encrypted"
            output_filename = f"{name_without_ext}{suffix}.pdf"
            output_path = os.path.join(self.output_dir_var.get(), output_filename)
            
            # Ensure unique filename
            counter = 1
            base_path = output_path
            while os.path.exists(output_path):
                name_part = os.path.splitext(base_path)[0]
                output_path = f"{name_part}_{counter}.pdf"
                counter += 1
            
            # Apply encryption with enhanced security for e-signed PDFs
            if has_signatures:
                # For e-signed PDFs, use more restrictive permissions
                permissions = 0  # Force no permissions for maximum security
                
            encrypt_dict = {
                "user_pw": user_password,
                "owner_pw": owner_password,
                "permissions": permissions,
            }
            
            # Save with encryption and validation
            doc.save(output_path, encryption=fitz.PDF_ENCRYPT_AES_256, **encrypt_dict)
            doc.close()
            doc = None
            
            # Verify encryption worked
            self.verify_encryption(output_path, user_password)
            
        except Exception as e:
            if doc:
                try:
                    doc.close()
                except:
                    pass
            raise Exception(f"Encryption failed: {str(e)}")
    
    def detect_signatures_for_encryption(self, doc):
        """Detect digital signatures in PDF for encryption purposes"""
        try:
            for page_num in range(doc.page_count):
                page = doc[page_num]
                
                # Check for signature widgets
                for widget in page.widgets():
                    if widget.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE:
                        return True
                
                # Check for signature annotations
                for annot in page.annots():
                    if hasattr(annot, 'type') and len(annot.type) > 1 and annot.type[1] == 'Sig':
                        return True
                        
            # Check metadata for signature indicators
            metadata = doc.metadata
            if metadata:
                sig_indicators = ['signature', 'signed', 'digital', 'certificate', 'esign']
                metadata_str = str(metadata).lower()
                for indicator in sig_indicators:
                    if indicator in metadata_str:
                        return True
                        
            return False
        except Exception:
            return True  # Assume signed if detection fails (safer approach)
    
    def verify_encryption(self, file_path, password):
        """Verify that encryption was applied correctly"""
        try:
            # Try to open without password (should fail)
            try:
                test_doc = fitz.open(file_path)
                test_doc.close()
                raise Exception("File not properly encrypted - can open without password")
            except:
                pass  # Expected to fail
            
            # Try to open with password (should succeed)
            test_doc = fitz.open(file_path)
            if test_doc.needs_pass:
                if not test_doc.authenticate(password):
                    test_doc.close()
                    raise Exception("Password authentication failed")
            
            # Verify content is accessible with password
            if test_doc.page_count == 0:
                test_doc.close()
                raise Exception("Encrypted file appears corrupted")
                
            test_doc.close()
            
        except Exception as e:
            # Clean up failed encryption
            try:
                os.remove(file_path)
            except:
                pass
            raise Exception(f"Encryption verification failed: {str(e)}")
    
    def encryption_finished(self):
        """Called when encryption is finished"""
        self.encrypt_button.config(state='normal')
        self.status_label.config(text="Complete")
        
        # Show simplified completion message
        result = messagebox.askquestion("Complete", 
                                      "Encryption completed\n\nOpen output folder?",
                                      icon='question')
        if result == 'yes':
            self.open_encrypted_folder()
    
    def debug_coordinates(self, canvas_x, canvas_y, pdf_x, pdf_y):
        """Debug coordinate transformation"""
        print(f"Canvas: ({canvas_x:.1f}, {canvas_y:.1f}) -> PDF: ({pdf_x:.1f}, {pdf_y:.1f})")
        print(f"Image size: {self.image_width}x{self.image_height}, Zoom: {self.zoom_level}")
        
        # Test reverse transformation
        if hasattr(self, 'image_width'):
            page = self.pdf_document[self.current_page]
            page_rect = page.rect
            scale_x = self.image_width / page_rect.width
            scale_y = self.image_height / page_rect.height
            
            back_x = pdf_x * scale_x
            back_y = pdf_y * scale_y
            print(f"Back to canvas: ({back_x:.1f}, {back_y:.1f})")
            print(f"Difference: ({abs(canvas_x - back_x):.1f}, {abs(canvas_y - back_y):.1f})")
            print("---")
    
    def update_file_count(self):
        """Update the file count display"""
        count = len(self.file_tree.get_children())
        if count == 0:
            self.file_count_label.config(text="No files selected", foreground="red")
            self.encrypt_button.config(state='disabled')
        elif count == 1:
            self.file_count_label.config(text="1 file ready", foreground="green")
            self.encrypt_button.config(state='normal')
        else:
            self.file_count_label.config(text=f"{count} files ready", foreground="green")
            self.encrypt_button.config(state='normal')
    
    def fit_to_screen(self):
        """Fit the PDF page to the canvas size with race condition protection"""
        if not self.pdf_document or self.current_page < 0:
            return
        
        try:
            # Force GUI updates to ensure canvas geometry is available
            self.canvas.update_idletasks()



            # Get canvas dimensions
            canvas_width = self.canvas.winfo_width()
            canvas_height = self.canvas.winfo_height()
            
            if canvas_width <= 1 or canvas_height <= 1:
                # Canvas still not rendered, schedule single retry
                self.canvas.after(200, self.fit_to_screen)
                return
            
            # Get page dimensions
            page = self.pdf_document[self.current_page]
            page_rect = page.rect
            page_width = page_rect.width
            page_height = page_rect.height
            
            # Validate page dimensions to prevent division by zero
            if page_width <= 0 or page_height <= 0:
                print(f"Warning: Invalid page dimensions {page_width}x{page_height}")
                return
            
            # Calculate zoom to fit both width and height with some padding
            padding = 20
            zoom_x = max(0.1, (canvas_width - padding) / page_width)  # Minimum zoom 0.1
            zoom_y = max(0.1, (canvas_height - padding) / page_height)  # Minimum zoom 0.1
            
            # Use the smaller zoom to ensure it fits both dimensions
            self.zoom_level = min(zoom_x, zoom_y, 5.0)  # Maximum zoom 5.0
            
            # Update the display
            self.update_page_display()
            
        except Exception as e:
            print(f"Error in fit_to_screen: {e}")
            # Fallback to 100% zoom on error
            self.zoom_level = 1.0
            self.update_page_display()
    
    def on_canvas_configure(self, event):
        """Handle canvas resize events"""
        if self.zoom_var.get() == "Fit to Screen":
            # Only auto-fit if we're in fit-to-screen mode
            self.fit_to_screen()

    def get_selected_quality_scale(self):
        debug(f"Selected quality: {self.quality_var.get()}")
        """Get the current scale from the quality dropdown"""
        quality_map = {
            "Most Storage Efficient (1x1)": 1.0,
            "Balanced (2x2)": 2.0,
            "High Quality (3x3)": 3.0,
            "Best Resolution (4x4)": 4.0
        }
        if hasattr(self, 'quality_var'):
            return quality_map.get(self.quality_var.get(), 1.0)
        return 1.0

    def get_jpeg_quality_for_scale(self, scale):
        """Get JPEG quality percentage based on selected scale"""
        quality_map = {
            1.0: 60,   # Most Storage Efficient - Lower JPEG quality for smaller files
            2.0: 75,   # Balanced - Good balance
            3.0: 85,   # High Quality - Better quality
            4.0: 95    # Best Resolution - Highest quality
        }
        return quality_map.get(scale, 75)  # Default to 75% quality

if __name__ == "__main__":
    root = tk.Tk()
    app = PDFRedactionApp(root)
    root.mainloop()