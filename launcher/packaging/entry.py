"""PyInstaller entry point (the package itself uses relative imports)."""

import sys

from saca_launcher.app import main

if __name__ == "__main__":
    sys.exit(main())
