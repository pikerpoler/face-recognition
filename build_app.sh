#!/bin/bash
# ============================================================================
# Face Recognition - Build macOS App Bundle
# ============================================================================
# This script builds a standalone macOS .app bundle using PyInstaller.
# 
# Prerequisites:
#   - Conda environment 'face' must be active (or have all dependencies installed)
#   - PyInstaller must be installed: pip install pyinstaller
#
# Usage:
#   ./build_app.sh           # Build the app
#   ./build_app.sh --clean   # Clean and rebuild
#   ./build_app.sh --dmg     # Build and create DMG installer
# ============================================================================

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=================================================="
echo "  Face Recognition - App Builder"
echo "==================================================${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Parse arguments
CLEAN=false
CREATE_DMG=false
for arg in "$@"; do
    case $arg in
        --clean)
            CLEAN=true
            ;;
        --dmg)
            CREATE_DMG=true
            ;;
    esac
done

# Check if PyInstaller is installed
if ! python3 -c "import PyInstaller" 2>/dev/null; then
    echo -e "${YELLOW}PyInstaller not found. Installing...${NC}"
    pip install pyinstaller
fi

# Clean previous builds if requested
if [ "$CLEAN" = true ]; then
    echo -e "${YELLOW}Cleaning previous builds...${NC}"
    rm -rf build/ dist/ __pycache__/
    find . -name "*.pyc" -delete
    find . -name "__pycache__" -type d -delete
fi

# Check if spec file exists
if [ ! -f "FaceRecognition.spec" ]; then
    echo -e "${RED}Error: FaceRecognition.spec not found!${NC}"
    exit 1
fi

echo -e "${GREEN}Step 1/3:${NC} Building application..."
echo ""

# Run PyInstaller
pyinstaller FaceRecognition.spec --noconfirm

# Check if build succeeded
if [ -d "dist/Face Recognition.app" ]; then
    echo ""
    echo -e "${GREEN}Step 2/3:${NC} Build complete!"
    
    # Get app size
    APP_SIZE=$(du -sh "dist/Face Recognition.app" | cut -f1)
    echo -e "  App size: ${YELLOW}$APP_SIZE${NC}"
    echo ""
    
    # Create DMG if requested
    if [ "$CREATE_DMG" = true ]; then
        echo -e "${GREEN}Step 3/3:${NC} Creating DMG installer..."
        
        DMG_NAME="FaceRecognition-$(date +%Y%m%d).dmg"
        DMG_PATH="dist/$DMG_NAME"
        
        # Remove old DMG if exists
        rm -f "$DMG_PATH"
        
        # Create DMG
        hdiutil create -volname "Face Recognition" \
            -srcfolder "dist/Face Recognition.app" \
            -ov -format UDZO \
            "$DMG_PATH"
        
        if [ -f "$DMG_PATH" ]; then
            DMG_SIZE=$(du -sh "$DMG_PATH" | cut -f1)
            echo -e "  DMG created: ${YELLOW}$DMG_PATH${NC} ($DMG_SIZE)"
        fi
    else
        echo -e "${GREEN}Step 3/3:${NC} Skipping DMG (use --dmg to create)"
    fi
    
    echo ""
    echo -e "${GREEN}=================================================="
    echo "  Build Successful!"
    echo "==================================================${NC}"
    echo ""
    echo "Your app is ready at:"
    echo -e "  ${YELLOW}dist/Face Recognition.app${NC}"
    echo ""
    echo "To run the app:"
    echo "  open \"dist/Face Recognition.app\""
    echo ""
    echo "To distribute:"
    echo "  1. Copy 'Face Recognition.app' to /Applications"
    echo "  2. Or create a DMG: ./build_app.sh --dmg"
    echo ""
    echo -e "${YELLOW}Note:${NC} First launch may be slow as macOS verifies the app."
    echo "If blocked by Gatekeeper, right-click and select 'Open'."
    echo ""
else
    echo ""
    echo -e "${RED}=================================================="
    echo "  Build Failed!"
    echo "==================================================${NC}"
    echo ""
    echo "Check the output above for errors."
    echo "Common issues:"
    echo "  - Missing dependencies: pip install -r requirements.txt"
    echo "  - dlib not installed: conda install -c conda-forge dlib"
    echo ""
    exit 1
fi
