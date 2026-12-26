"""
fuji/examples.py: `fuji examples` copies the ready-made programs

Whoever installs with the one-line command only gets the executable. The lessons
say to run `fuji tracks/.../x.fj`, so this command creates `fuji-examples/` with
the same paths as the repository: the same command works inside `fuji-examples`
and in the code cloned from GitHub.

It never deletes or overwrites: a file that already exists (and that the student
may have changed) stays as it is.
"""

import shutil
import sys
from pathlib import Path

DEFAULT_FOLDER = "fuji-examples"

# folder in the repository -> a file that proves it is the right one
GROUPS = {"examples": "01-hello.fj", "tracks": "robotics/examples"}


def find_folder(folder: str) -> Path | None:
    """Where the folder is: inside the package without Python or in the cloned code."""
    candidates = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)) / folder)
        candidates.append(Path(sys.executable).parent / folder)
    candidates.append(Path(__file__).resolve().parent.parent / folder)
    return next((c for c in candidates if (c / GROUPS[folder]).exists()), None)


def _box(*lines):
    print("╔══ FUJI ERROR " + "═" * 60)
    for line in lines:
        print(f"║  {line}")
    print("╚" + "═" * 74)


def copy_examples(destination: str | None = None) -> bool:
    destination = destination or DEFAULT_FOLDER
    origins = {group: find_folder(group) for group in GROUPS}
    if None in origins.values():
        _box("The example programs were not found in this Fuji installation.",
             "Tip: get them on GitHub: https://github.com/NovaDev27/fuji/tree/master/examples")
        return False

    root = Path(destination)
    if root.exists() and not root.is_dir():
        _box(f"'{destination}' already exists and it is a file, not a folder.",
             "Tip: pick another name:  fuji examples other-folder")
        return False

    added, kept = 0, 0
    for group, origin in origins.items():
        for file in sorted(origin.rglob("*")):
            if not file.is_file() or "__pycache__" in file.parts:
                continue
            target = root / group / file.relative_to(origin)
            if target.exists():
                kept += 1
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, target)
            added += 1

    print(f"The example programs are in: {root.resolve()}")
    if added:
        print(f"  {added} file(s) copied.")
    if kept:
        print(f"  {kept} file(s) already existed and were left as they were (nothing was deleted).")
    print()
    print("Now enter the folder and run your first program:")
    print(f"  cd {destination}")
    print("  fuji examples/01-hello.fj")
    return True
