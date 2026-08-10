# Load local Python compatibility packages before KSRE imports them.
python early:
    import os
    import sys

    for _pm_rel in ("portmaster-packages", "python-packages"):
        try:
            renpy.add_python_directory(_pm_rel)
        except Exception:
            pass

        _pm_abs = os.path.join(renpy.config.gamedir, _pm_rel)
        while _pm_abs in sys.path:
            sys.path.remove(_pm_abs)
        sys.path.insert(0, _pm_abs)
