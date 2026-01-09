# Face Recognition Application

A face recognition application with multiple UI options, featuring drag & drop folder selection and real-time progress tracking.

## Quick Start

### Automatic Installation (Fresh VM)

On a fresh macOS VM, simply run:

```bash
bash install.sh
```

Or make it executable and run directly:

```bash
chmod +x install.sh
./install.sh
```

The installation script will:
1. ✅ Install Homebrew (if needed)
2. ✅ Install Python 3 (if needed)
3. ✅ Install Miniconda (if needed)
4. ✅ Create conda environment `face`
5. ✅ Install all dependencies
6. ✅ Set up the launcher script

### Running the App

After installation, just **double-click** `Face Recognition.command` in the project folder!

Or run from terminal:
```bash
./"Face Recognition.command"
```

### Manual Installation

If you prefer to install manually:

```bash
# 1. Install dependencies via Homebrew (macOS)
brew install python3

# 2. Install Miniconda
# Download from: https://docs.conda.io/en/latest/miniconda.html

# 3. Create environment
conda create -n face python=3.10 -y
conda activate face

# 4. Install Python packages
pip install -r requirements.txt

# 5. Run the app
python3 ui_customtkinter.py  # or ui_tkinter.py
```

## Branches

This project has multiple UI implementations:

- **`main`**: Core architecture (API, Service layer)
- **`ui-tkinter`**: Native Tkinter GUI
- **`ui-customtkinter`**: Modern CustomTkinter GUI (dark/light theme)

Switch branches with:
```bash
git checkout ui-tkinter        # Native look
git checkout ui-customtkinter  # Modern look
```

## Features

- 📁 **Drag & Drop**: Drag folders directly into the UI
- 🎚️ **Tolerance Control**: Adjust matching strictness (0.1-1.0)
- 📊 **Progress Tracking**: Real-time progress bar and status
- ☑️ **Distance Display**: Optional distance values in results
- 🎨 **Modern UI**: Dark/light theme support (CustomTkinter)
- 🚀 **Easy Launch**: Double-click launcher script

## Usage

1. **Known People Folder**: Folder containing images of people you want to identify
   - Filename = person's name (e.g., `woman 1.jpg` → name: "woman 1")
   - Each image should ideally contain one face

2. **Unknown Pictures Folder**: Images where you want to find and identify faces

3. **Output Folder**: Where annotated images will be saved
   - Images will have bounding boxes and labels drawn on them

4. **Tolerance**: Controls matching strictness
   - Lower (e.g., 0.4) = stricter, fewer false positives
   - Higher (e.g., 0.8) = more lenient, more matches

5. **Show Distance**: Display face distance values in results (useful for tuning tolerance)

6. Click **"RUN PROGRAM"** and wait for processing to complete!

## Requirements

- macOS (tested on macOS 13+)
- Python 3.10+
- ~2GB disk space for conda environment and dependencies

## Troubleshooting

### "Conda command not found" after installation
```bash
source ~/.zshrc  # or ~/.bashrc
# Then run the install script again
```

### Drag & drop not working
Make sure `tkinterdnd2` is installed:
```bash
conda activate face
pip install tkinterdnd2
```

### Permission errors
Make sure the launcher is executable:
```bash
chmod +x "Face Recognition.command"
```

## CLI Usage

You can also use the original CLI:

```bash
conda activate face
python face_recognition_cli.py <known_folder> <unknown_folder> <output_folder> [--tolerance 0.6] [--show-distance]
```

## Downloads

Download the latest release: [GitHub Releases](https://github.com/pikerpoler/face-recognition/releases)

## Project Structure

```
face recognition/
├── install.sh                    # Installation script
├── build_app.sh                  # Build script for .app bundle
├── upload_release.sh             # Upload to GitHub releases
├── Face Recognition.command      # Double-click launcher
├── requirements.txt              # Python dependencies
├── face_recognition_api.py       # Core API (pure logic)
├── face_recognition_service.py   # Service layer (I/O handling)
├── face_recognition_cli.py       # CLI wrapper
├── ui_common.py                  # Shared utilities
├── ui_tkinter.py                 # Tkinter UI
└── ui_customtkinter.py           # CustomTkinter UI
```

## License

This project uses the `face_recognition` library by Adam Geitgey.
