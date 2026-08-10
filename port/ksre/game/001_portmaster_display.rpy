# Keep KSRE's 1920x1080 layout, but render to the R36S framebuffer.
init -500 python:
    import os

    try:
        config.physical_width = int(os.environ.get("PM_SCREEN_WIDTH", "640"))
        config.physical_height = int(os.environ.get("PM_SCREEN_HEIGHT", "480"))
    except Exception:
        config.physical_width = 640
        config.physical_height = 480

    try:
        preferences.fullscreen = True
    except Exception:
        pass
