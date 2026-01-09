#!/bin/bash
# Face Recognition - Complete Installation Script
# This script installs everything needed on a fresh macOS VM

set -e  # Exit on any error

echo "=================================================="
echo "  Face Recognition - Installation Script"
echo "=================================================="
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo -e "${GREEN}Step 1/8:${NC} Checking for Homebrew..."
if ! command -v brew &> /dev/null; then
    echo -e "${YELLOW}Homebrew not found. Installing Homebrew...${NC}"
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    
    # Add Homebrew to PATH for Apple Silicon Macs
    if [[ -f "/opt/homebrew/bin/brew" ]]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
        echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
    fi
else
    echo -e "${GREEN}✓${NC} Homebrew already installed"
fi

echo ""
echo -e "${GREEN}Step 2/8:${NC} Checking for Python 3..."
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}Python 3 not found. Installing via Homebrew...${NC}"
    brew install python3
else
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    echo -e "${GREEN}✓${NC} Python 3 found: $PYTHON_VERSION"
fi

echo ""
echo -e "${GREEN}Step 3/8:${NC} Checking for Miniconda..."
CONDA_INSTALL_DIR="$HOME/miniconda3"
BREW_CONDA_PATH="/opt/homebrew/Caskroom/miniconda/base"

if [ -d "$BREW_CONDA_PATH" ] || [ -d "$CONDA_INSTALL_DIR" ] || command -v conda &> /dev/null; then
    echo -e "${GREEN}✓${NC} Conda already installed"
    
    # Find conda path
    if command -v conda &> /dev/null; then
        CONDA_BASE=$(conda info --base 2>/dev/null || echo "$BREW_CONDA_PATH")
    elif [ -d "$BREW_CONDA_PATH" ]; then
        CONDA_BASE="$BREW_CONDA_PATH"
    else
        CONDA_BASE="$CONDA_INSTALL_DIR"
    fi
    
    # Source conda init
    if [ -f "$CONDA_BASE/etc/profile.d/conda.sh" ]; then
        source "$CONDA_BASE/etc/profile.d/conda.sh"
    fi
else
    echo -e "${YELLOW}Miniconda not found. Installing Miniconda...${NC}"
    
    # Detect architecture
    ARCH=$(uname -m)
    if [ "$ARCH" = "arm64" ]; then
        CONDA_URL="https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-arm64.sh"
    else
        CONDA_URL="https://repo.anaconda.com/miniconda/Miniconda3-latest-MacOSX-x86_64.sh"
    fi
    
    CONDA_INSTALLER="/tmp/miniconda.sh"
    curl -L -o "$CONDA_INSTALLER" "$CONDA_URL"
    bash "$CONDA_INSTALLER" -b -p "$CONDA_INSTALL_DIR"
    rm "$CONDA_INSTALLER"
    
    # Initialize conda
    "$CONDA_INSTALL_DIR/bin/conda" init zsh
    "$CONDA_INSTALL_DIR/bin/conda" init bash
    
    # Source conda
    source "$CONDA_INSTALL_DIR/etc/profile.d/conda.sh"
    CONDA_BASE="$CONDA_INSTALL_DIR"
fi

echo ""
echo -e "${GREEN}Step 4/8:${NC} Creating conda environment 'face'..."

# Accept conda Terms of Service if needed (suppress errors if already accepted)
echo -e "${YELLOW}Accepting conda Terms of Service...${NC}"
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/main 2>/dev/null || true
conda tos accept --override-channels --channel https://repo.anaconda.com/pkgs/r 2>/dev/null || true

if conda env list | grep -q "^face "; then
    echo -e "${YELLOW}Environment 'face' already exists. Removing old environment...${NC}"
    conda env remove -n face -y
fi

conda create -n face python=3.10 -y
source "$CONDA_BASE/etc/profile.d/conda.sh"
conda activate face

echo ""
echo -e "${GREEN}Step 5/8:${NC} Adding conda-forge channel (for dlib)..."
# Add conda-forge channel for dlib
conda config --add channels conda-forge
conda config --set channel_priority strict

echo ""
echo -e "${GREEN}Step 6/8:${NC} Installing Python dependencies..."

# Install dlib and face_recognition via conda (pre-built binaries, no compilation needed)
echo -e "${YELLOW}Installing dlib and face_recognition via conda (pre-built)...${NC}"
conda install -c conda-forge dlib -y

# Upgrade pip first
pip install --upgrade pip

# Install other dependencies via pip
echo -e "${YELLOW}Installing other Python packages via pip...${NC}"
pip install face_recognition numpy Pillow click setuptools\<81 customtkinter tkinterdnd2

echo ""
echo -e "${GREEN}Step 7/7:${NC} Setting up launcher script..."

# Update launcher to use the correct conda path
LAUNCHER_SCRIPT="$SCRIPT_DIR/Face Recognition.command"

# Detect conda path
if [ -d "$BREW_CONDA_PATH" ]; then
    CONDA_PATH="$BREW_CONDA_PATH/etc/profile.d/conda.sh"
elif [ -d "$CONDA_INSTALL_DIR" ]; then
    CONDA_PATH="$CONDA_INSTALL_DIR/etc/profile.d/conda.sh"
else
    CONDA_PATH=$(conda info --base)/etc/profile.d/conda.sh
fi

# Determine which UI to launch (check which branch or default to customtkinter)
if [ -f "ui_customtkinter.py" ]; then
    UI_SCRIPT="ui_customtkinter.py"
elif [ -f "ui_tkinter.py" ]; then
    UI_SCRIPT="ui_tkinter.py"
else
    UI_SCRIPT="ui_customtkinter.py"  # Default
fi

cat > "$LAUNCHER_SCRIPT" << EOF
#!/bin/bash
# Face Recognition App Launcher (Silent)
# Double-click this file to launch the app

# Get the directory where this script is located
DIR="\$( cd "\$( dirname "\${BASH_SOURCE[0]}" )" && pwd )"

# Initialize conda and run in background, hiding terminal output
source "$CONDA_PATH" 2>/dev/null
conda activate face 2>/dev/null

# Run the app in background and close this terminal
cd "\$DIR"
nohup python3 $UI_SCRIPT >/dev/null 2>&1 &

# Close this terminal window
osascript -e 'tell application "Terminal" to close front window' &
exit
EOF

chmod +x "$LAUNCHER_SCRIPT"

echo ""
echo -e "${GREEN}Step 8/8:${NC} Installation complete!"
echo ""
echo -e "${GREEN}=================================================="
echo "  Installation Successful!"
echo "==================================================${NC}"
echo ""
echo "To run the app:"
echo "  • Double-click 'Face Recognition.command'"
echo "  • Or run: ./\"Face Recognition.command\""
echo ""
echo "To activate the environment manually:"
echo "  source $CONDA_PATH"
echo "  conda activate face"
echo "  python3 $UI_SCRIPT"
echo ""
echo -e "${YELLOW}Note:${NC} If this is your first time installing conda,"
echo "you may need to restart your terminal or run:"
echo "  source ~/.zshrc  (or ~/.bashrc)"
echo ""
