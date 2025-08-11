# PDF Redaction & Encryption Tool

A comprehensive GUI application for PDF redaction and batch encryption, similar to Adobe Acrobat functionality.

## Features

### 📝 PDF Redaction
- **Visual Redaction**: Click and drag to mark areas for redaction
- **Real-time Preview**: See redaction areas highlighted in red
- **Page Navigation**: Navigate through multi-page documents with thumbnails
- **Zoom Controls**: Multiple zoom levels for precise redaction
- **Permanent Removal**: Content is permanently removed from the PDF (not just hidden)

### 🔐 Batch PDF Encryption
- **Dual Password System**:
  - **User Password**: Required for viewing the PDF
  - **Owner Password**: Required for modifying permissions
- **Granular Permissions**: Control printing, copying, modifying, and annotation rights
- **Batch Processing**: Encrypt multiple PDFs at once
- **Progress Tracking**: Real-time progress and status updates
- **Flexible Input**: Add individual files or entire folders

## Installation

```bash
# Install required dependencies
pip install PyMuPDF Pillow

# Or use the requirements file
pip install -r requirements.txt
```

## Usage

### Running the Application
```bash
python3 test.py
```

### Quick Demo
```bash
python3 demo.py
```

## Interface Overview

### Redaction Tab
1. **Open PDF**: Load any PDF file for redaction
2. **Enable Redaction**: Enter redaction mode with crosshair cursor
3. **Draw Redactions**: Click and drag over sensitive content
4. **Navigate Pages**: Use arrow buttons or click thumbnails
5. **Zoom**: Select zoom level from dropdown (50% - 200%)
6. **Save**: Export redacted PDF with content permanently removed

### Encryption Tab
1. **File Selection**: Add individual PDFs or entire folders
2. **Password Setup**: Configure viewing and permission passwords
3. **Permissions**: Set allowed actions (print, copy, modify, annotate)
4. **Output Directory**: Choose where encrypted PDFs are saved
5. **Access Files**: Use "Open Folder" button to view encrypted files
6. **Batch Process**: Encrypt all selected files with progress tracking

## Technical Details

- **PDF Engine**: PyMuPDF (fitz) for robust PDF manipulation
- **GUI Framework**: tkinter for cross-platform compatibility
- **Image Processing**: Pillow for PDF-to-image conversion
- **Encryption**: AES-256 encryption for maximum security
- **Threading**: Background processing to maintain UI responsiveness

## Security Features

- **Permanent Redaction**: Content is completely removed, not just visually hidden
- **Strong Encryption**: AES-256 encryption standard
- **Permission Control**: Granular control over PDF usage rights
- **Password Protection**: Separate passwords for viewing and editing permissions

## File Structure

```
/Users/vansh/Downloads/PDF/
├── test.py              # Main application
├── demo.py              # Demo script with documentation
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## System Requirements

- Python 3.7+
- macOS, Windows, or Linux
- 50MB+ free disk space
- GUI display capability

## License

This tool is for educational and legitimate business purposes. Ensure compliance with local laws regarding PDF manipulation and encryption.
