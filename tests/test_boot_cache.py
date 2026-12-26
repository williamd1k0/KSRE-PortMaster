"""Exercise the engine bootstrap without game files or a display."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HELPER = Path(__file__).resolve().parents[1] / "port/ksre/tools/boot_cache.py"


class BootCacheTests(unittest.TestCase):
    def test_cache_is_reused_and_scoped_to_engine_imports(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            runtime = root / "mounted runtime"
            package = runtime / "renpy"
            package.mkdir(parents=True)
            cache = root / "engine cache"
            (package / "__init__.py").write_text(
                "def import_all():\n"
                "    from . import loader\n"
                "    return loader.value\n"
            )
            (package / "loader.py").write_text("value = 42\n")
            entry = runtime / "startRENPY.py"
            entry.write_text(
                "import renpy, sys\n"
                "assert __name__ == '__main__' and sys.argv == [__file__]\n"
                "assert renpy.import_all() == 42\n"
                "assert renpy.import_all.__module__ == 'renpy'\n"
                "assert sys.pycache_prefix is None\n"
            )
            command = [sys.executable, "-I", str(HELPER), str(entry), str(cache)]
            subprocess.run(command, check=True)
            loader, = cache.rglob("loader.*.pyc")
            stamp = loader.stat().st_mtime_ns
            subprocess.run(command, check=True)
            self.assertEqual(loader.stat().st_mtime_ns, stamp)
            self.assertFalse(list(runtime.rglob("*.pyc")))
