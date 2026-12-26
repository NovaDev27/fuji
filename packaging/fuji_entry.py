"""Entry point of the packages without Python. Does the same as `fuji`."""
import sys

# PyInstaller (Mac and Linux) already sets this. The Windows package runs on the
# official Python that comes inside it: there is no pip there either, so Fuji must
# give the same tips.
sys.frozen = True

from fuji.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
