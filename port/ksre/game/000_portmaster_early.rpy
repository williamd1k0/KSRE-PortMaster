# Load local Python compatibility packages before KSRE imports them.
python early:
    import os
    import sys

    # Insert the official folder first so the PortMaster compatibility folder
    # ends up at sys.path[0]. The previous order accidentally gave KSRE's real
    # pypresence package priority on the handheld.
    for _pm_rel in ("python-packages", "portmaster-packages"):
        try:
            renpy.add_python_directory(_pm_rel)
        except Exception:
            pass

        _pm_abs = os.path.join(renpy.config.gamedir, _pm_rel)
        while _pm_abs in sys.path:
            sys.path.remove(_pm_abs)
        sys.path.insert(0, _pm_abs)

    # Import it now so later python-early blocks always receive the offline
    # implementation from sys.modules, even if they modify sys.path again.
    try:
        import pypresence as _pm_pypresence
        print("[KSRE PortMaster] pypresence: %s" % getattr(_pm_pypresence, "__file__", "built-in"))
    except Exception as _pm_presence_error:
        print("[KSRE PortMaster] WARNING: pypresence override failed: %s" % _pm_presence_error)
