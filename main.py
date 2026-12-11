#!/usr/bin/env python3
"""
main.py — Entry point da linguagem Fuji (compatibilidade)
Uso: python main.py <arquivo.fj>
     python main.py --tokens <arquivo.fj>
     python main.py --ast   <arquivo.fj>
     python main.py --repl
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fuji.cli import main

if __name__ == "__main__":
    main()
