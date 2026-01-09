#!/bin/bash
# ============================================================================
# Face Recognition - Upload Release to GitHub
# ============================================================================
# This script builds the app and uploads it as a GitHub release asset.
# 
# Prerequisites:
#   - GitHub CLI installed: brew install gh
#   - Authenticated with GitHub: gh auth login
#   - Build dependencies (see build_app.sh)
#
# Usage:
#   ./upload_release.sh [version] [--dmg] [--skip-build]
#   
#   version:      Release version tag (e.g., v1.0.0). If not provided, 
#                 will prompt or use current date.
#   --dmg:        Upload DMG instead of .app bundle
#   --skip-build: Skip building and upload existing dist/ files
# ============================================================================

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}=================================================="
echo "  Face Recognition - Release Uploader"
echo "==================================================${NC}"
echo ""

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Parse arguments
VERSION=""
UPLOAD_DMG=false
SKIP_BUILD=false

for arg in "$@"; do
    case $arg in
        --dmg)
            UPLOAD_DMG=true
            ;;
        --skip-build)
            SKIP_BUILD=true
            ;;
        --*)
            # Skip flags
            ;;
        *)
            if [ -z "$VERSION" ]; then
                VERSION="$arg"
            fi
            ;;
    esac
done

# Check if GitHub CLI is installed
if ! command -v gh &> /dev/null; then
    echo -e "${RED}Error: GitHub CLI (gh) not found!${NC}"
    echo ""
    echo "Install it with:"
    echo "  brew install gh"
    echo ""
    echo "Then authenticate:"
    echo "  gh auth login"
    exit 1
fi

# Check if authenticated
if ! gh auth status &> /dev/null; then
    echo -e "${RED}Error: Not authenticated with GitHub!${NC}"
    echo ""
    echo "Authenticate with:"
    echo "  gh auth login"
    exit 1
fi

# Get version/tag
if [ -z "$VERSION" ]; then
    # Try to get version from git tag or use date
    LATEST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
    if [ -n "$LATEST_TAG" ]; then
        echo -e "${YELLOW}Latest tag: $LATEST_TAG${NC}"
        read -p "Enter new version tag (or press Enter to use date-based): " VERSION
    else
        read -p "Enter version tag (or press Enter to use date-based): " VERSION
    fi
    
    if [ -z "$VERSION" ]; then
        VERSION="v$(date +%Y%m%d)"
        echo -e "${YELLOW}Using date-based version: $VERSION${NC}"
    fi
fi

# Ensure version starts with 'v'
if [[ ! "$VERSION" =~ ^v ]]; then
    VERSION="v$VERSION"
fi

# Build the app if not skipping
if [ "$SKIP_BUILD" = false ]; then
    echo -e "${GREEN}Step 1/4:${NC} Activating conda environment..."
    
    # Find and activate conda environment
    CONDA_INSTALL_DIR="$HOME/miniconda3"
    BREW_CONDA_PATH="/opt/homebrew/Caskroom/miniconda/base"
    
    # Find conda base
    if command -v conda &> /dev/null; then
        CONDA_BASE=$(conda info --base 2>/dev/null || echo "")
    elif [ -d "$BREW_CONDA_PATH" ]; then
        CONDA_BASE="$BREW_CONDA_PATH"
    elif [ -d "$CONDA_INSTALL_DIR" ]; then
        CONDA_BASE="$CONDA_INSTALL_DIR"
    else
        echo -e "${RED}Error: Conda not found!${NC}"
        echo "Please install conda or activate the 'face' environment manually."
        exit 1
    fi
    
    # Source conda
    if [ -f "$CONDA_BASE/etc/profile.d/conda.sh" ]; then
        source "$CONDA_BASE/etc/profile.d/conda.sh"
    else
        echo -e "${RED}Error: Conda initialization script not found!${NC}"
        exit 1
    fi
    
    # Activate face environment
    if conda env list | grep -q "^face "; then
        echo -e "${GREEN}Activating conda environment 'face'...${NC}"
        conda activate face
    else
        echo -e "${RED}Error: Conda environment 'face' not found!${NC}"
        echo "Create it with: ./install.sh"
        exit 1
    fi
    
    echo ""
    echo -e "${GREEN}Step 2/4:${NC} Building application..."
    echo ""
    
    BUILD_ARGS=""
    if [ "$UPLOAD_DMG" = true ]; then
        BUILD_ARGS="--dmg"
    fi
    
    if [ -f "build_app.sh" ]; then
        ./build_app.sh $BUILD_ARGS
    else
        echo -e "${RED}Error: build_app.sh not found!${NC}"
        exit 1
    fi
else
    echo -e "${YELLOW}Skipping build (using existing files in dist/)${NC}"
    echo ""
fi

# Determine what to upload
if [ "$UPLOAD_DMG" = true ]; then
    # Find the most recent DMG
    DMG_FILE=$(ls -t dist/*.dmg 2>/dev/null | head -n 1)
    if [ -z "$DMG_FILE" ] || [ ! -f "$DMG_FILE" ]; then
        echo -e "${RED}Error: DMG file not found in dist/!${NC}"
        echo "Build with: ./build_app.sh --dmg"
        exit 1
    fi
    UPLOAD_FILE="$DMG_FILE"
    UPLOAD_NAME="FaceRecognition-${VERSION}.dmg"
else
    # Upload .app bundle as a zip
    APP_PATH="dist/Face Recognition.app"
    if [ ! -d "$APP_PATH" ]; then
        echo -e "${RED}Error: App bundle not found at $APP_PATH!${NC}"
        exit 1
    fi
    
    # Create a zip of the app bundle
    ZIP_NAME="FaceRecognition-${VERSION}-macOS.zip"
    ZIP_PATH="dist/$ZIP_NAME"
    
    echo -e "${GREEN}Step 3/4:${NC} Creating zip archive..."
    cd dist
    rm -f "$ZIP_NAME"
    zip -r "$ZIP_NAME" "Face Recognition.app" -q
    cd ..
    
    UPLOAD_FILE="$ZIP_PATH"
    UPLOAD_NAME="$ZIP_NAME"
fi

if [ ! -f "$UPLOAD_FILE" ]; then
    echo -e "${RED}Error: File to upload not found: $UPLOAD_FILE${NC}"
    exit 1
fi

FILE_SIZE=$(du -sh "$UPLOAD_FILE" | cut -f1)
echo -e "${GREEN}Ready to upload:${NC}"
echo -e "  File: ${YELLOW}$UPLOAD_FILE${NC} ($FILE_SIZE)"
echo -e "  Name: ${YELLOW}$UPLOAD_NAME${NC}"
echo ""

# Check if release exists
echo -e "${GREEN}Creating/updating GitHub release..."
echo ""

if gh release view "$VERSION" &> /dev/null; then
    echo -e "${YELLOW}Release $VERSION already exists. Adding asset...${NC}"
    gh release upload "$VERSION" "$UPLOAD_FILE" --clobber
    echo ""
    echo -e "${GREEN}✓${NC} Asset uploaded to existing release: $VERSION"
else
    echo -e "${YELLOW}Creating new release: $VERSION${NC}"
    
    # Get release notes (if RELEASE_NOTES.md exists, use it; otherwise use default)
    if [ -f "RELEASE_NOTES.md" ]; then
        NOTES=$(cat RELEASE_NOTES.md)
    else
        NOTES="Face Recognition $VERSION

## Changes
- See commit history for details

## Installation
1. Download the \`.zip\` file (or \`.dmg\` if available)
2. Extract the \`Face Recognition.app\` to your Applications folder
3. Right-click and select 'Open' on first launch (macOS Gatekeeper)"
    fi
    
    gh release create "$VERSION" \
        --title "Face Recognition $VERSION" \
        --notes "$NOTES" \
        "$UPLOAD_FILE"
    
    echo ""
    echo -e "${GREEN}✓${NC} Release created and asset uploaded: $VERSION"
fi

echo ""
echo -e "${GREEN}=================================================="
echo "  Upload Successful!"
echo "==================================================${NC}"
echo ""
echo "View release at:"
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
echo -e "  ${YELLOW}https://github.com/$REPO/releases/tag/$VERSION${NC}"
echo ""
