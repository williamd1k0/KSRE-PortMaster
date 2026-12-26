# Desktop only, in an isolated KSRE 2.0.1 copy. See docs/startup-research.md.
# Count unique archive members opened, stub the intro and exit at the first menu frame.
python early:
    import os as _probe_os
    import time as _probe_time
    import renpy.loader as _probe_loader

    _probe_start = float(_probe_os.environ.get("PM_BOOT_T0", _probe_time.time()))
    _probe_opened = set()

    def _probe_archive(name):
        stream = _probe_loader.load_from_archive(name)
        if stream is not None:
            _probe_opened.add(name)
        return stream

    _probe_hooks = _probe_loader.file_open_callbacks
    _probe_hooks[_probe_hooks.index(_probe_loader.load_from_archive)] = _probe_archive

init 1100 python:
    config.gl2 = False

    def _probe_report(stage):
        elapsed = _probe_time.time() - _probe_start
        files = _probe_opened.copy()
        scripts = {n for n in files if n.endswith(".rpyc")}
        images = {n for n in files if n.endswith((".png", ".jpg"))}
        with open("/proc/self/status") as status:
            rss = next(line.split()[1] for line in status if line.startswith("VmRSS:"))
        print("BOOT_PROBE %s seconds=%.3f rss_kib=%s scripts=%d images=%d" %
              (stage, elapsed, rss, len(scripts), len(images)))
        expected = {n for _, index in _probe_loader.archives for n in index if n.endswith(".rpyc")}
        if config.defer_tl_scripts:
            expected = {n for n in expected if not n.startswith("tl/") or
                        n.split("/")[1] in ("None", preferences.language)}
        assert scripts == expected, sorted(scripts ^ expected)
        if preferences.language:
            assert renpy.game.script.translator.strings[preferences.language].translations

    def _probe_intro(*args, **kwargs):
        _probe_report("intro")
        return True

    renpy.movie_cutscene = _probe_intro
    _probe_draw = renpy.display.core.Interface.draw_screen

    def _probe_frame(self, root_widget, fullscreen_video, draw):
        _probe_draw(self, root_widget, fullscreen_video, draw)
        if draw and renpy.get_screen("main_menu"):
            _probe_report("menu")
            renpy.quit()

    renpy.display.core.Interface.draw_screen = _probe_frame
