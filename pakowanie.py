"""Launcher dla PyInstallera (uruchamia pakiet app jako program): python pakowanie.py"""
import sys

from app.main import main

if __name__ == "__main__":
    sys.exit(main())
