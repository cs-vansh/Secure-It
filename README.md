# Secure-It v3.0

A comprehensive GUI application for PDF redaction and batch encryption using PyMuPDF and tkinter.

## User Interface

#### Redaction
<img width="600" height="362" alt="Redaction" src="https://github.com/user-attachments/assets/4855f6e6-5eaf-4613-8f08-afb35c3112b2" />

#### Batch Encryption
<img width="600" height="362" alt="Screenshot 2025-12-04 at 18 20 18" src="https://github.com/user-attachments/assets/cfe5dffb-a014-4b6b-b09b-b8ca6679840e" />

#### Settings
<img width="600" height="362" alt="Screenshot 2025-12-04 at 18 19 48" src="https://github.com/user-attachments/assets/8175fa07-2bdb-4141-95b2-833954be7e97" />

## Features

### PDF Redaction
- **Interactive Redaction**: Click and drag to select areas for redaction
- **Multi-page Navigation**: Navigate with thumbnails and page controls
- **Advanced Zoom**: Controls with fit-to-screen mode for optimal viewing
- **Intelligent Method Selection**: Three redaction methods with automatic fallback:
  - **Rebuild Method** - Complete PDF reconstruction (smallest file size - 90KB vs 1.4MB)
  - **Advanced Method** - Image-based redaction for e-signed/protected PDFs
  - **Standard Method** - Native PyMuPDF redaction for regular PDFs
- **Quality Control**: User-selectable quality levels (Most Storage Efficient to Best Resolution)
- **Smart Processing**: Automatic signature detection and appropriate method selection
- **User-Friendly**: Undo last redaction, clear all redactions, right-click to remove specific areas
- **Optimized Output**: Quality-based JPEG compression (60-95%) for file size optimization

### Batch Encryption
- **Batch Processing**: Select multiple PDF files or entire folders
- **Dual Password System**: Separate user (viewing) and owner (permissions) passwords
- **Military-Grade Security**: AES-256 encryption
- **Restrictive Permissions**: Default security with no printing/copying/editing/annotations
- **Progress Tracking**: Real-time progress bar and status updates for batch operations
- **Smart Naming**: Automatic file naming with conflict resolution and version detection
- **Enhanced Security**: Special handling for e-signed PDFs with maximum security restrictions

### Configuration & Settings
- **Configurable Paths**: Set default output directories for redacted and encrypted PDFs
- **Persistent Settings**: Automatically saved configuration including folder paths and passwords
- **Smart Defaults**: Downloads/Redacted_PDFs and Downloads/Encrypted_PDFs with desktop fallback
- **Open Folder Integration**: Direct folder access buttons for both redaction and encryption outputs

### User Experience Improvements
- **Streamlined Workflow**: Clean automatic processing without interrupting dialog boxes
- **Comprehensive Error Handling**: Detailed error messages and fallback options
- **File Size Optimization**: Prioritized method order for smallest possible output files (93% reduction)
- **Cross-Platform Support**: Optimized for macOS, Windows, and Linux

## Installation

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Install Dependencies
```bash
pip install PyMuPDF Pillow
```

### Alternative Installation
```bash
pip install -r requirements.txt
```

## Usage

### Run the Application
```bash
python3 main.py
```

### Using the Application
1. **PDF Redaction**: Open the redaction tab, load a PDF, enable redaction mode, and click-drag to mark sensitive areas
2. **Batch Encryption**: Switch to encryption tab, add PDF files or folders, set passwords, and start encryption
3. **Settings**: Use the settings button to configure default output folders and permanent owner passwords

## Building Executable

### Install PyInstaller
```bash
pip install pyinstaller
```

### Build for macOS
```bash
pyinstaller "Secure-It v3.0.spec"
```

### Build for Other Platforms
```bash
pyinstaller --windowed --onefile --name "Secure-It-v3" main.py
```

## Dependencies

### Core Requirements
- **Python 3.7+** - Programming language runtime
- **PyMuPDF (fitz)** - PDF manipulation, rendering, and redaction engine
- **Pillow (PIL)** - Image processing and JPEG compression
- **tkinter** - GUI framework (included with Python standard library)

### System Requirements
- **macOS**: Fully tested and optimized
- **Windows**: Compatible with Windows 10/11
- **Linux**: Compatible with modern Linux distributions

## Technical Details

### Redaction Methods
1. **Rebuild Method** (Default Priority)
   - Complete PDF reconstruction for maximum security
   - Smallest file size output (up to 93% reduction)
   - Best for final document distribution

2. **Advanced Method** (Fallback)
   - Image-based processing for protected/e-signed PDFs
   - Handles complex PDF structures
   - Quality-controlled JPEG compression

3. **Standard Method** (Final Fallback)
   - Native PyMuPDF redaction for standard PDFs
   - Fastest processing for simple documents
   - Maintains original PDF structure where possible

### Security Features
- **AES-256 Encryption** for batch encryption
- **Zero-permission default** (no print/copy/edit/annotate)
- **Automatic signature detection** and secure handling
- **Multiple verification layers** to ensure complete redaction

## Version History

### v3.0 (Current)
- Fixed open output folder functionality with separate redaction/encryption paths
- Optimized redaction method priority for file size efficiency
- Added quality-based JPEG compression with user selection
- Implemented automatic fallback system with comprehensive error handling
- Streamlined workflow by removing interrupting dialog boxes
- Enhanced settings management with persistent configuration

### Previous Versions
- v2.0: Added batch encryption and dual password system
- v1.0: Initial release with basic PDF redaction capabilities

## Future Enhancements

- **Image Format Support**: Extend redaction capabilities to image formats (JPG, PNG, TIFF)
- **Batch Redaction**: Apply redaction templates to multiple PDFs
- **Advanced UI Features**: 
  - Drag-and-drop support for files
  - Enhanced scrolling and navigation
  - Custom redaction templates and shapes
- **Additional Security**: Digital signatures and watermarking support
- **Performance Optimization**: Multi-threading for large file processing

