#!/usr/bin/env python3
"""
Screen Recorder for Quarto Lexical Editor
Usage: python tools/record_screen.py
"""

import subprocess
import os
import datetime
import sys

OUTPUT_DIR = os.path.expanduser("~/Movies")
TIMESTAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, f"quarto_editor_{TIMESTAMP}.mp4")

print("=" * 50)
print("Quarto Lexical Editor - Screen Recorder")
print("=" * 50)
print(f"\nOutput: {OUTPUT_FILE}")
print("\nStarting recording in 3 seconds...")
print("Press Ctrl+C to stop recording\n")

# Check if ffmpeg is available
ffmpeg_available = subprocess.run(["which", "ffmpeg"], capture_output=True).returncode == 0

failed = not ffmpeg_available
if ffmpeg_available:
    # Use ffmpeg for recording
    print("Using ffmpeg...")
    try:
        subprocess.run([
            "ffmpeg",
            "-f", "avfoundation",
            "-i", "1",  # screen capture
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            OUTPUT_FILE
        ], check=True)
    except KeyboardInterrupt:
        print("\nRecording stopped")
    except Exception:
        failed = True

if failed:
    # Fallback: open macOS screen recording UI
    print("Using macOS Screen Recording...")
    print("\nPlease use one of the following methods:")
    print("1. Cmd+Shift+5 -> Select area -> Record")
    print("2. Ctrl+Cmd+N (QuickTime) -> New Screen Recording")
    print("\nOr install ffmpeg: brew install ffmpeg")
    sys.exit(1)

print(f"\nSaved to: {OUTPUT_FILE}")
