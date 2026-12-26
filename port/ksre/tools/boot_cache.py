"""Use a writable bytecode cache only while importing the mounted Ren'Py engine."""

import os
import runpy
import sys


def main():
    entry, cache = sys.argv[1:]
    sys.argv = [entry]
    original_prefix = sys.pycache_prefix
    sys.pycache_prefix = cache

    # The isolated interpreter needs the engine path until startRENPY.py
    # installs it itself. No game script has run at this point.
    sys.path.append(os.path.dirname(entry))
    try:
        import renpy
    finally:
        sys.path.pop()

    import_all = renpy.import_all

    def import_engine():
        renpy.import_all = import_all
        try:
            return import_all()
        finally:
            # Leave game packages and subsequent imports on their usual paths.
            sys.pycache_prefix = original_prefix

    renpy.import_all = import_engine
    runpy.run_path(entry, run_name="__main__")


if __name__ == "__main__":
    main()
