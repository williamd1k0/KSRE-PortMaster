# R36S performance profile for KSRE's 1920x1080 assets and animated effects.
# Set PM_PERFORMANCE_PROFILE=0 in the launcher environment to disable it.
init 999 python:
    import os

    _pm_performance_enabled = os.environ.get("PM_PERFORMANCE_PROFILE", "1") != "0"

    if _pm_performance_enabled:
        # The RK3326 has 1 GB of shared memory. KSRE otherwise asks Ren'Py for a
        # 400 MB image cache and predicts 100 statements ahead.
        config.image_cache_size = None
        config.image_cache_size_mb = 192
        config.predict_statements = min(config.predict_statements, 32)
        config.rollback_length = min(config.rollback_length, 128)

        # KSRE is entirely 2D. Avoid allocating a depth buffer and keep large
        # composite images inside a texture size older handheld GPUs handle.
        config.depth_size = 0
        config.max_texture_size = (2048, 2048)
        config.fbo_size = (2048, 2048)
        config.cache_surfaces = False
        config.optimize_texture_bounds = True

        # Three quick redraws are enough for the handheld's buffered display.
        # The Ren'Py default is twelve, which wastes work after every line.
        config.fast_redraw_frames = 3
        config.transition_screens = False
        config.log_events = False

        preferences.gl_framerate = 30
        preferences.gl_powersave = True
        preferences.gl_tearing = False
        preferences.performance_test = False
        preferences.transitions = 0

        try:
            persistent.parallax = False
            persistent.blinking_arrow = False
        except Exception:
            pass

        def _pm_register_image(name, displayable):
            try:
                renpy.image(name, displayable)
            except Exception as exc:
                renpy.log("PortMaster: could not simplify image %s: %s" % (name, exc))

        def _pm_loadable(filename):
            try:
                return renpy.loadable(filename)
            except Exception:
                return False

        # The original crowd changes full-screen textures every second. A still
        # frame keeps the scene readable and removes a permanent redraw source.
        _pm_crowd = "vfx/crowd1.png"
        if _pm_loadable(_pm_crowd):
            _pm_register_image("crowd", _pm_crowd)
            try:
                _pm_register_image("crowd_ss", sunset(_pm_crowd))
                _pm_register_image("crowd_ni", night(_pm_crowd))
                _pm_register_image("crowd_fb", past(_pm_crowd))
                _pm_register_image("crowd_ni_fb", past_night(_pm_crowd))
            except Exception as exc:
                renpy.log("PortMaster: could not create crowd variants: %s" % exc)

        # One rain layer at 5 FPS replaces two dissolving six-frame layers.
        _pm_rain_frames = (
            "vfx/fx-rain-bg1.png",
            "vfx/fx-rain-bg4.png",
        )
        if all(_pm_loadable(item) for item in _pm_rain_frames):
            _pm_rain = Animation(
                _pm_rain_frames[0], 0.2,
                _pm_rain_frames[1], 0.2,
            )
            _pm_register_image("rain normal", Transform(_pm_rain, xalign=0.5, yalign=1.0))
            _pm_register_image("rain medium", Transform(_pm_rain, xalign=0.5, yalign=1.0, alpha=0.6))
            _pm_register_image("rain light", Transform(_pm_rain, xalign=0.5, yalign=1.0, alpha=0.3))

        # Retain weather and ending ambience with fewer particle displayables.
        if _pm_loadable("vfx/snowflake.png"):
            _pm_snow_bg = SnowBlossom(
                Transform("vfx/snowflake.png", size=(5, 5)),
                count=6, yspeed=(144, 216), start=3.0, border=50,
                xspeed=(20, 50), fast=True)
            _pm_snow_fg = SnowBlossom(
                "vfx/snowflake.png", count=10, start=3.0, border=50,
                xspeed=(20, 50), yspeed=(216, 324), fast=True)
            _pm_register_image("snowbg", _pm_snow_bg)
            _pm_register_image("snowfg", _pm_snow_fg)
            _pm_register_image("snow", Composite(
                (1920, 1080), (0, 0), _pm_snow_bg, (0, 0), _pm_snow_fg))

        if _pm_loadable("vfx/sakura.png"):
            _pm_register_image("sakura", SnowBlossom(
                anim.Filmstrip("vfx/sakura.png", (20, 20), (2, 1), 0.25),
                xspeed=(150, 100), yspeed=(135, 270), count=20, fast=True))

        if _pm_loadable("vfx/dandelion.png"):
            _pm_dandelion_bg = SnowBlossom(
                Transform("vfx/dandelion.png", size=(13, 16)),
                count=6, border=25, xspeed=(50, 100), yspeed=(-54, -18),
                start=8.0, fast=False, horizontal=True)
            _pm_dandelion_fg = SnowBlossom(
                "vfx/dandelion.png", count=4, border=25,
                xspeed=(100, 200), yspeed=(-72, -27), start=8.0,
                fast=False, horizontal=True)
            _pm_register_image("dandeliontbg", _pm_dandelion_bg)
            _pm_register_image("dandeliontfg", _pm_dandelion_fg)
            _pm_register_image("dandelions thin", Composite(
                (1920, 1080), (0, 0), _pm_dandelion_bg,
                (0, 0), _pm_dandelion_fg))
            _pm_register_image("dandelionsbg thin", _pm_dandelion_bg)
            _pm_register_image("dandelionsfg thin", _pm_dandelion_fg)

            _pm_dandelion_dense_bg = SnowBlossom(
                Transform("vfx/dandelion.png", size=(13, 16)),
                count=10, border=25, xspeed=(50, 100), yspeed=(-54, -18),
                start=8.0, fast=True, horizontal=True)
            _pm_dandelion_dense_fg = SnowBlossom(
                "vfx/dandelion.png", count=6, border=25,
                xspeed=(100, 200), yspeed=(-72, -27), start=8.0,
                fast=True, horizontal=True)
            _pm_register_image("dandeliondbg", _pm_dandelion_dense_bg)
            _pm_register_image("dandeliondfg", _pm_dandelion_dense_fg)
            _pm_register_image("dandelions dense", Composite(
                (1920, 1080), (0, 0), _pm_dandelion_dense_bg,
                (0, 0), _pm_dandelion_dense_fg))
            _pm_register_image("dandelionsbg dense", _pm_dandelion_dense_bg)
            _pm_register_image("dandelionsfg dense", _pm_dandelion_dense_fg)

        if _pm_loadable("vfx/dandelion_blur.png"):
            _pm_register_image("dandelions_blurbg", SnowBlossom(
                Transform("vfx/dandelion_blur.png", size=(13, 16)),
                count=10, border=25, xspeed=(50, 100), yspeed=(-54, -18),
                start=8.0, fast=True, horizontal=True))
            _pm_register_image("dandelions_blurfg", SnowBlossom(
                "vfx/dandelion_blur.png", count=6, border=25,
                xspeed=(100, 200), yspeed=(-72, -27), start=8.0,
                fast=True, horizontal=True))

        # Full-screen cosmetic loops become still or low-rate effects. These do
        # not affect dialogue, choices, route state, or save compatibility.
        if _pm_loadable("vfx/noise1.png"):
            _pm_register_image("noiseoverlay", Tile(
                Transform("vfx/noise1.png", alpha=0.1)))

        if _pm_loadable("vfx/steam1.png"):
            _pm_register_image("steam", "vfx/steam1.png")
            _pm_register_image("steam2", "vfx/steam1.png")

        if _pm_loadable("bgs/misc_sky_ni.jpg"):
            _pm_register_image("nightsky rotation", "bgs/misc_sky_ni.jpg")

        if _pm_loadable("vfx/fw1.png") and _pm_loadable("vfx/fw5.png"):
            _pm_blank_frame = Null(1920, 1080)
            _pm_register_image("fireworks", Animation(
                "vfx/fw1.png", 0.6, _pm_blank_frame, 1.2,
                "vfx/fw5.png", 0.6, _pm_blank_frame, 1.2))
            _pm_register_image("fireshine", Animation(
                Solid("#FFFFFF0C"), 0.6, Solid("#00000000"), 1.2))

        if _pm_loadable("event/hanako_fw.png"):
            _pm_register_image("hanako_fw", "event/hanako_fw.png")

        # The stock Drugs displayable renders hundreds of text objects into a
        # 3840x1080 surface at 25 FPS. Render a representative sheet once.
        _pm_drugs_text = """Disopyramide     Warfarin     Diltiazem     Felodipine     Propanolol
Procainamide     Heparin     Phenytoin     Verapamil     Quinidine
5mg/day     400mg/day     15ml/day     100mg/day     10ml/48hrs
bradycardia     insomnia     nausea     dizziness     hallucinations
heart failure     hypotension     fatigue     abnormal vision
Flecainide     Carteolol     Penbutolol     ventricular fibrillation
25ml/day     200mg/12hrs     50mg/12hrs     500mg/48hrs"""
        _pm_register_image("drugs", Composite(
            (3840, 1080), (100, 120), Text(
                _pm_drugs_text, size=46, color="#000", line_spacing=44)))

        renpy.log("PortMaster: R36S performance profile enabled (30 FPS, 192 MB cache).")
