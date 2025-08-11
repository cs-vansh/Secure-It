# Secure-It

A GUI application for PDF redaction and batch encryption using PyMuPDF and tkinter.

## Features

### PDF Redaction
- Click and drag to select areas for redaction
- Multi-page navigation with thumbnails
- Zoom controls and fit-to-screen mode
- Three redaction methods for different PDF types:
  - Standard PyMuPDF redaction
  - Image-based redaction for signed PDFs
  - Complete PDF rebuild for maximum security
- Automatic signature detection and appropriate handling
- Undo and clear redaction functions

### Batch Encryption
- Select multiple PDF files or entire folders
- Dual password system (user/owner passwords)
- AES-256 encryption
- Default restrictive permissions (no printing/copying/editing/annotations)
- Progress tracking for batch operations
- Automatic file naming with conflict resolution

## Installation

```bash
pip install PyMuPDF Pillow
```

## Usage

```bash
python3 main.py
```

## Building Executable

```bash
pip install pyinstaller
pyinstaller Secure-It\ v2.0.spec
```

## Dependencies

- Python 3.7+
- PyMuPDF (fitz) - PDF manipulation and rendering
- Pillow (PIL) - Image processing
- tkinter - GUI framework (included with Python)

## Future Enhancements

- **Image Format Support**: Add redaction capabilities for image formats (IMG, JPEG, PNG, etc.)
- **Cross-Platform Compatibility**: Full testing and optimization for Linux and Windows (currently works on macOS)
- **UI Improvements**: 
  - Enhanced scrolling (scroll anywhere on screen)
  - Improved dialog boxes
  - Better font rendering and sizing
- **Drag and Drop**: Direct drag-and-drop support for PDFs in both redaction and encryption tabs

