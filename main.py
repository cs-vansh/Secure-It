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

class PDFRedactionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("PDF Redaction & Encryption Tool")
        self.root.geometry("1400x900")  # Increased window size
        self.root.configure(bg="#f0f0f0")
        
        # Make window start maximized (cross-platform)
        try:
            self.root.state('zoomed')  # Windows/Linux
        except:
            # macOS doesn't support 'zoomed', so we'll maximize manually
            self.root.update_idletasks()
            width = self.root.winfo_screenwidth()
            height = self.root.winfo_screenheight()
            self.root.geometry(f"{width}x{height}+0+0")
        
        # Variables
        self.current_pdf_path = None
        self.pdf_document = None
        self.current_page = 0
        self.zoom_level = 1.0
        self.redaction_areas = []  # List of redaction rectangles
        self.is_redacting = False
        self.start_x = None
        self.start_y = None
        
        # Style configuration
        self.setup_styles()
        
        # Create main interface
        self.create_main_interface()
        
    def setup_styles(self):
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
        
    def create_main_interface(self):
        """Create the main application interface"""
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Create tabs
        self.create_redaction_tab()
        self.create_encryption_tab()
        
    def create_redaction_tab(self):
        """Create the PDF redaction tab"""
        redaction_frame = ttk.Frame(self.notebook)
        self.notebook.add(redaction_frame, text="PDF Redaction")
        
        # Top toolbar
        toolbar = ttk.Frame(redaction_frame)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        # File operations
        ttk.Button(toolbar, text="Open PDF", command=self.open_pdf,
                  style='Action.TButton').pack(side=tk.LEFT, padx=5)
        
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
        
        ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        
        # Zoom controls - Add fit-to-screen option
        ttk.Label(toolbar, text="Zoom:").pack(side=tk.LEFT, padx=5)
        self.zoom_var = tk.StringVar(value="Fit to Screen")
        zoom_combo = ttk.Combobox(toolbar, textvariable=self.zoom_var, 
                                 values=["Fit to Screen", "50%", "75%", "100%", "125%", "150%", "200%"],
                                 width=12, state="readonly")
        zoom_combo.pack(side=tk.LEFT, padx=5)
        zoom_combo.bind('<<ComboboxSelected>>', self.on_zoom_change)
        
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
        
    def create_encryption_tab(self):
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
        
        # Bind mousewheel to canvas for smooth scrolling
        def _on_mousewheel(event):
            main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        def _bind_to_mousewheel(event):
            main_canvas.bind_all("<MouseWheel>", _on_mousewheel)
            main_canvas.bind_all("<Button-4>", lambda e: main_canvas.yview_scroll(-1, "units"))  # Linux
            main_canvas.bind_all("<Button-5>", lambda e: main_canvas.yview_scroll(1, "units"))   # Linux
        
        def _unbind_from_mousewheel(event):
            main_canvas.unbind_all("<MouseWheel>")
            main_canvas.unbind_all("<Button-4>")
            main_canvas.unbind_all("<Button-5>")
        
        main_canvas.bind('<Enter>', _bind_to_mousewheel)
        main_canvas.bind('<Leave>', _unbind_from_mousewheel)
        
        # Title
        title_label = ttk.Label(scrollable_frame, text="Batch PDF Encryption", 
                               font=('Arial', 16, 'bold'))
        title_label.pack(pady=20)
        
        # Output settings - MOVED TO TOP
        output_frame = ttk.LabelFrame(scrollable_frame, text="Output Settings", padding=15)
        output_frame.pack(fill=tk.X, padx=20, pady=10)
        
        output_dir_frame = ttk.Frame(output_frame)
        output_dir_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(output_dir_frame, text="Output Directory:", width=15).pack(side=tk.LEFT)
        # Set default output directory to Desktop/encrypted_pdfs
        desktop_path = os.path.join(os.path.expanduser("~"), "Desktop", "encrypted_pdfs")
        self.output_dir_var = tk.StringVar(value=desktop_path)
        ttk.Entry(output_dir_frame, textvariable=self.output_dir_var,
                 width=50).pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        ttk.Button(output_dir_frame, text="Browse", 
                  command=self.browse_output_dir).pack(side=tk.RIGHT, padx=5)
        ttk.Button(output_dir_frame, text="Open Folder", 
                  command=self.open_output_folder).pack(side=tk.RIGHT, padx=5)
        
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
                              show="*", width=30)
        user_entry.pack(side=tk.LEFT, padx=10, fill=tk.X, expand=True)
        
        # Owner password (permissions)
        owner_frame = ttk.Frame(password_frame)
        owner_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(owner_frame, text="Owner Password (Permissions):", width=25).pack(side=tk.LEFT)
        self.owner_password_var = tk.StringVar()
        owner_entry = ttk.Entry(owner_frame, textvariable=self.owner_password_var,
                               show="*", width=30)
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
        """Open a PDF file for redaction"""
        file_path = filedialog.askopenfilename(
            title="Select PDF File",
            filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                if self.pdf_document:
                    self.pdf_document.close()
                
                self.pdf_document = fitz.open(file_path)
                self.current_pdf_path = file_path
                self.current_page = 0
                self.redaction_areas = []
                
                self.update_page_display()
                self.create_thumbnails()
                
                # If fit-to-screen is selected, apply it after loading
                if self.zoom_var.get() == "Fit to Screen":
                    self.canvas.after(100, self.fit_to_screen)  # Delay to ensure canvas is rendered
                
                messagebox.showinfo("Success", f"PDF loaded successfully!\\nPages: {len(self.pdf_document)}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open PDF: {str(e)}")
    
    def update_page_display(self):
        """Update the current page display"""
        if not self.pdf_document:
            return
            
        try:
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
        """Create thumbnails for all pages"""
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
        
        # Generate thumbnails
        for i in range(len(self.pdf_document)):
            try:
                page = self.pdf_document[i]
                mat = fitz.Matrix(0.3, 0.3)  # Small scale for thumbnails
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
        """Handle zoom level change"""
        zoom_text = self.zoom_var.get()
        if zoom_text == "Fit to Screen":
            self.fit_to_screen()
        else:
            self.zoom_level = float(zoom_text.replace('%', '')) / 100.0
            self.update_page_display()
    
    def toggle_redaction(self):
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
        
        page = self.pdf_document[self.current_page]
        page_rect = page.rect
        
        # Use stored image dimensions for accurate scaling
        if not hasattr(self, 'image_width') or not hasattr(self, 'image_height'):
            return None
            
        # Direct scaling from canvas pixels to PDF points
        scale_x = page_rect.width / self.image_width
        scale_y = page_rect.height / self.image_height
        
        pdf_x1 = x1 * scale_x
        pdf_y1 = y1 * scale_y
        pdf_x2 = x2 * scale_x
        pdf_y2 = y2 * scale_y
        
        return fitz.Rect(min(pdf_x1, pdf_x2), min(pdf_y1, pdf_y2),
                        max(pdf_x1, pdf_x2), max(pdf_y1, pdf_y2))
    
    def pdf_to_canvas_coords(self, pdf_rect):
        """Convert PDF coordinates back to canvas coordinates for display"""
        if not self.pdf_document:
            return None
        
        page = self.pdf_document[self.current_page]
        page_rect = page.rect
        
        # Use stored image dimensions for accurate scaling
        if not hasattr(self, 'image_width') or not hasattr(self, 'image_height'):
            return None
        
        # Direct scaling from PDF points to canvas pixels
        scale_x = self.image_width / page_rect.width
        scale_y = self.image_height / page_rect.height
        
        canvas_x1 = pdf_rect.x0 * scale_x
        canvas_y1 = pdf_rect.y0 * scale_y
        canvas_x2 = pdf_rect.x1 * scale_x
        canvas_y2 = pdf_rect.y1 * scale_y
        
        return (canvas_x1, canvas_y1, canvas_x2, canvas_y2)
    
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
        """Clear all redaction areas"""
        self.redaction_areas = []
        self.canvas.delete("redaction")
        self.canvas.delete("temp_redaction")
    
    def save_redacted_pdf(self):
        """Save the PDF with redactions applied"""
        if not self.pdf_document or not self.redaction_areas:
            messagebox.showwarning("Warning", "No PDF loaded or no redactions to apply.")
            return
        
        # Ask for output file
        output_path = filedialog.asksaveasfilename(
            title="Save Redacted PDF",
            defaultextension=".pdf",
            filetypes=[("PDF files", "*.pdf")]
        )
        
        if output_path:
            try:
                # Create a copy of the document
                redacted_doc = fitz.open(self.current_pdf_path)
                
                # Apply redactions
                for redaction in self.redaction_areas:
                    page = redacted_doc[redaction['page']]
                    # Add redaction annotation
                    redact_annot = page.add_redact_annot(redaction['rect'])
                    redact_annot.set_colors(fill=[0, 0, 0])  # Black fill
                    redact_annot.update()
                
                # Apply all redactions
                for page_num in range(len(redacted_doc)):
                    page = redacted_doc[page_num]
                    page.apply_redactions()
                
                # Save the redacted document
                redacted_doc.save(output_path)
                redacted_doc.close()
                
                messagebox.showinfo("Success", f"Redacted PDF saved successfully to:\\n{output_path}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save redacted PDF: {str(e)}")
    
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
    
    def browse_output_dir(self):
        """Browse for output directory"""
        directory = filedialog.askdirectory(title="Select Output Directory")
        if directory:
            self.output_dir_var.set(directory)
    
    def open_output_folder(self):
        """Open the output directory in file manager"""
        import subprocess
        import platform
        
        output_dir = self.output_dir_var.get()
        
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
            print(f"Output folder location: {abs_path}")
    
    def start_encryption(self):
        """Start the batch encryption process"""
        # Validate inputs
        if not self.file_tree.get_children():
            messagebox.showwarning("Warning", "No PDF files selected for encryption.")
            return
        
        if not self.user_password_var.get() and not self.owner_password_var.get():
            messagebox.showwarning("Warning", "At least one password must be specified.")
            return
        
        # Create output directory if it doesn't exist
        output_dir = self.output_dir_var.get()
        os.makedirs(output_dir, exist_ok=True)
        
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
                    self.root.after(0, lambda: self.file_tree.item(item, values=(file_path, f'Error: {str(e)}')))
                
                # Update progress
                progress = ((i + 1) / total_files) * 100
                self.root.after(0, lambda p=progress: self.progress_var.set(p))
            
            # Finish
            self.root.after(0, self.encryption_finished)
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", f"Encryption failed: {str(e)}"))
            self.root.after(0, self.encryption_finished)
    
    def encrypt_single_pdf(self, input_path):
        """Encrypt a single PDF file"""
        # Open the PDF
        doc = fitz.open(input_path)
        
        # Prepare encryption parameters
        user_password = self.user_password_var.get()
        owner_password = self.owner_password_var.get()
        
        # Set permissions based on checkbox states
        # Starting with 0 (no permissions) - most restrictive by default
        permissions = 0
        
        # Only add permissions if explicitly enabled by user
        if self.print_allowed.get():
            permissions |= fitz.PDF_PERM_PRINT      # Enable printing
        if self.modify_allowed.get():
            permissions |= fitz.PDF_PERM_MODIFY     # Enable content modification
        if self.copy_allowed.get():
            permissions |= fitz.PDF_PERM_COPY       # Enable content copying/selection
        if self.annotate_allowed.get():
            permissions |= fitz.PDF_PERM_ANNOTATE   # Enable annotations/comments
        
        # Note: When permissions = 0 (default), all actions are blocked except viewing
        
        # Create output filename
        input_filename = Path(input_path).name
        output_path = os.path.join(self.output_dir_var.get(), f"encrypted_{input_filename}")
        
        # Save with encryption
        encrypt_dict = {
            "user_pw": user_password,
            "owner_pw": owner_password,
            "permissions": permissions,
        }
        
        doc.save(output_path, encryption=fitz.PDF_ENCRYPT_AES_256, **encrypt_dict)
        doc.close()
    
    def encryption_finished(self):
        """Called when encryption is finished"""
        self.encrypt_button.config(state='normal')
        self.status_label.config(text="Encryption completed!")
        
        # Show completion message with option to open folder
        result = messagebox.askquestion("Encryption Complete", 
                                      "PDF encryption completed successfully!\n\n" +
                                      f"Files saved to: {os.path.abspath(self.output_dir_var.get())}\n\n" +
                                      "Would you like to open the output folder?",
                                      icon='question')
        if result == 'yes':
            self.open_output_folder()
    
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
        """Fit the PDF page to the canvas size"""
        if not self.pdf_document or self.current_page < 0:
            return
        
        # Get canvas dimensions
        canvas_width = self.canvas.winfo_width()
        canvas_height = self.canvas.winfo_height()
        
        if canvas_width <= 1 or canvas_height <= 1:
            # Canvas not yet rendered, try again later
            self.canvas.after(100, self.fit_to_screen)
            return
        
        # Get page dimensions
        page = self.pdf_document[self.current_page]
        page_rect = page.rect
        page_width = page_rect.width
        page_height = page_rect.height
        
        # Calculate zoom to fit both width and height with some padding
        padding = 20
        zoom_x = (canvas_width - padding) / page_width
        zoom_y = (canvas_height - padding) / page_height
        
        # Use the smaller zoom to ensure it fits both dimensions
        self.zoom_level = min(zoom_x, zoom_y)
        
        # Update the display
        self.update_page_display()
    
    def on_canvas_configure(self, event):
        """Handle canvas resize events"""
        if self.zoom_var.get() == "Fit to Screen":
            # Only auto-fit if we're in fit-to-screen mode
            self.fit_to_screen()

def main():
    """Main function to run the application"""
    root = tk.Tk()
    app = PDFRedactionApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
