#!/usr/bin/env python3
"""
main.py — runs Fuji straight from the source folder
Usage: python main.py <file.fj>
       python main.py --tokens <file.fj>
       python main.py --ast    <file.fj>
       python main.py --repl
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fuji.cli import main

if __name__ == "__main__":
    main()
