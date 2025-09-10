#!/usr/bin/env python3
"""
Launcher for Streamlit File Uploader
"""

import subprocess
import sys
import os

def main():
    print("🚀 Starting Streamlit File Uploader...")
    print("📱 This will open a web browser with the upload interface")
    print("🌐 The app will be available at: http://localhost:8501")
    print("\nPress Ctrl+C to stop the server when you're done.")
    
    try:
        # Run streamlit
        subprocess.run([
            sys.executable, "-m", "streamlit", "run", "streamlit_uploader.py",
            "--server.port", "8501",
            "--server.headless", "false",
            "--browser.gatherUsageStats", "false"
        ])
    except KeyboardInterrupt:
        print("\n👋 Streamlit server stopped. Goodbye!")
    except Exception as e:
        print(f"❌ Error starting Streamlit: {e}")
        print("Make sure Streamlit is installed: pip install streamlit")

if __name__ == "__main__":
    main()
