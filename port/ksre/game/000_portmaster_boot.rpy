# Ren'Py 8.3.4 reads the translation policy while scanning scripts, before init.
python early:
    def _pm_boot_enabled(option):
        import os
        return os.environ.get(option, os.environ.get("PM_KSRE_FAST_BOOT", "1")) == "1"

    if _pm_boot_enabled("PM_KSRE_DEFER_TRANSLATIONS"):
        renpy.config.defer_tl_scripts = True

    def _pm_limit_presplash():
        import time
        import renpy.display.presplash as splash

        if splash.window is None or splash.progress_bar is None:
            return

        pump = splash.pump_window
        # Match the engine's progress denominator, including its init milestones.
        total = len(renpy.game.script.script_files) + 23
        next_draw = 0.0
        full = False

        def limited_pump():
            nonlocal next_draw, full
            final = splash.pump_count + 1 >= total
            if not full and (final or time.monotonic() >= next_draw):
                # Always let the last frame through, even after a burst of skips.
                if final:
                    splash.last_pump_time = 0
                previous = splash.last_pump_time
                pump()
                if previous != splash.last_pump_time:
                    full = final
                    next_draw = time.monotonic() + 0.5
                return

            # Still advance the counter and let the engine process quit events.
            bar = splash.progress_bar
            splash.progress_bar = None
            try:
                pump()
            finally:
                splash.progress_bar = bar

        def restore():
            if splash.pump_window is limited_pump:
                splash.pump_window = pump

        renpy.session["pm_restore_presplash"] = restore
        splash.pump_window = limited_pump

    if _pm_boot_enabled("PM_KSRE_LIMIT_PRESPLASH"):
        _pm_limit_presplash()


init 1000 python:
    # Ren'Py creates this callback list after the early script scan.
    if "pm_restore_presplash" in renpy.session:
        config.start_callbacks.insert(0, renpy.session.pop("pm_restore_presplash"))

    def _pm_install_boot_gc():
        import gc
        import sys
        import renpy.display.core as core
        import renpy.exports.displayexports as displayexports

        if not gc.isenabled() or not hasattr(sys, "_getframe"):
            return

        # A full collection runs just before language activation. Limit the
        # next two explicit scans to young objects without changing global GC.
        class StartupCollection(object):
            def __init__(self, module, function):
                self.module = module
                self.code = getattr(function, "__code__", None)

            def __getattr__(self, name):
                return getattr(gc, name)

            def restore(self):
                if getattr(self.module, "gc", None) is self:
                    self.module.gc = gc

            def collect(self, generation=2):
                if generation != 2 or sys._getframe(1).f_code is not self.code:
                    return gc.collect(generation)
                self.restore()
                return gc.collect(1)

        targets = (
            StartupCollection(displayexports, displayexports.free_memory),
            StartupCollection(core, core.Interface.start),
        )
        pending = True

        def begin():
            nonlocal pending
            if not pending:
                return
            pending = False
            interface = renpy.display.interface
            if interface is None or interface.started:
                return
            if any(t.code is None or getattr(t.module, "gc", None) is not gc for t in targets):
                return
            for target in targets:
                target.module.gc = target

        def finish():
            nonlocal pending
            pending = False
            for target in targets:
                target.restore()

        # Restore unused hooks even if startup stops before the first display.
        config.change_language_callbacks.append(begin)
        config.display_start_callbacks.insert(0, finish)
        config.quit_callbacks.append(finish)

    if _pm_boot_enabled("PM_KSRE_BOOT_GC"):
        _pm_install_boot_gc()
