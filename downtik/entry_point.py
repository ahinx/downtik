import sys
import os

# Tambahkan path package agar relative import berfungsi
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from downtik.cli import main

if __name__ == "__main__":
    main()
