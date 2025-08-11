import PyInstaller.__main__

PyInstaller.__main__.run([
    'main.py',  # Main script to package
    '--windowed', 
    '--noconsole',  # No console window
    # '--onefile',  # Removed for macOS compatibility with --windowed
    '--icon=Logo.jpeg',  # Path to icon file
    '--name=PDFRedactionTool',  # Name of the executable
])
