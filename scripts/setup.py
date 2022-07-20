#!/usr/bin/env python3
"""
Setup script for L1 Blockchain
"""

import os
import sys
import subprocess

def install_dependencies():
    """Install project dependencies"""
    print("Installing dependencies...")
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def setup_directories():
    """Create necessary directories"""
    directories = ["wallets", "logs", "data", "config"]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"Created directory: {directory}")

def main():
    """Main setup function"""
    print("Setting up L1 Blockchain...")
    setup_directories()
    install_dependencies()
    print("Setup completed!")

if __name__ == "__main__":
    main()
