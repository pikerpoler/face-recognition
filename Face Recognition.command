#!/bin/bash
# Face Recognition App Launcher (Silent)
# Double-click this file to launch the app

# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Initialize conda and run in background, hiding terminal output
source /opt/homebrew/Caskroom/miniconda/base/etc/profile.d/conda.sh 2>/dev/null
conda activate face 2>/dev/null

# Run the app in background and close this terminal
cd "$DIR"
nohup python3 ui_customtkinter.py >/dev/null 2>&1 &

# Close this terminal window
osascript -e 'tell application "Terminal" to close front window' &
exit
