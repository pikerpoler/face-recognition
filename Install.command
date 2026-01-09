#!/bin/bash
# Face Recognition - Installation Launcher
# Double-click this file to run the installation script
# This will show all output in the terminal window

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Change to the script directory
cd "$DIR"

# Make install.sh executable if it isn't already
chmod +x install.sh

# Run the installation script
echo "Starting Face Recognition installation..."
echo "=========================================="
echo ""
./install.sh

# Keep terminal open after installation completes
echo ""
echo "=========================================="
echo "Installation script finished."
echo ""
echo "Press any key to close this window..."
read -n 1
