# Developer-only harness: copy as script.rpy into an EMPTY Ren'Py 8.3.4 game
# with 000, 004, 005 patches, portmaster-packages and a short video/probe.mkv.
# Run with SDL_AUDIODRIVER=dummy; this simulates MPV, not its video output.
define config.name = "KSRE MPV lifecycle validation"
define config.screen_width = 640
define config.screen_height = 480
define config.save_directory = None

init python:
    # Match the port's disabled startup benchmark; otherwise the SDK silently
    # starts the interface before splashscreen and masks this regression.
    preferences.performance_test = False
    if renpy.os.environ.get("RENPY_RENDERER") == "sw":
        config.gl2 = False
    _pm_probe_calls = 0
    def _pm_probe_play(*args):
        global _pm_probe_calls
        _pm_probe_calls += 1
        # The device report skipped its opening movie before reaching the menu.
        if _pm_probe_calls == 1:
            return _pm_mpv_os.environ.get("PM_PROBE_SPLASH_OUTCOME", "skip") == "skip"
        return False

    def _pm_probe_error(short, full, traceback_fn):
        print("MPV_LIFECYCLE_PROBE_FAILED\n" + full, flush=True)
        raise SystemExit(1)

    config.exception_handler = _pm_probe_error

init 1100 python:
    # Enable startup setup with a simulated installed player, while using the
    # real FFmpeg converter. Disable substitutions to reproduce KSRE's UI.
    _pm_mpv_player = "simulated-mpv"
    _pm_mpv_outputs = [[]]
    _pm_mpv.play = _pm_probe_play
    config.new_substitutions = False

label splashscreen:
    # No pause/interaction before this call: KSRE plays 4ls.mkv before the
    # first Interface.start(). This catches the double set_mode regression.
    $ assert _pm_auto_preparer.job is not None
    $ assert _pm_auto_preparer.job.done.is_set()
    $ assert _pm_auto_preparer.job.percent == 100
    $ _pm_probe_setup_job = _pm_auto_preparer.job
    $ _pm_mpv_player = "simulated-mpv"
    $ _pm_mpv_outputs = [[]]
    $ _pm_mpv.play = _pm_probe_play
    $ renpy.movie_cutscene("video/probe.mkv")
    return

screen pm_probe_menu():
    timer 0.1 action Return(True)

label main_menu:
    call screen pm_probe_menu
    $ assert renpy.display.interface.started
    return

label start:
    $ _pm_mpv_player = "simulated-mpv"
    $ _pm_mpv_outputs = [[]]
    $ _pm_mpv.play = _pm_probe_play
    $ renpy.music.play("video/probe.mkv", loop=True)
    $ renpy.pause(0.2)
    $ renpy.movie_cutscene("video/probe.mkv")
    scene expression Solid("#224488")
    $ renpy.pause(0.2)
    # Mirror the cinema gallery's muted music + stop_music=False call.
    $ renpy.music.set_volume(0.0)
    $ renpy.movie_cutscene("video/probe.mkv", stop_music=False)
    scene expression Solid("#448822")
    $ renpy.pause(0.2)
    $ assert _pm_probe_calls == 3
    $ assert _pm_auto_preparer.job is _pm_probe_setup_job
    $ assert _pm_audio_module.get_channel("music").context.secondary_volume == 0.0
    $ assert renpy.music.get_playing("music") is not None
    $ renpy.music.set_volume(1.0)
    # A failed external player must return to working internal playback.
    $ _pm_mpv.play = lambda *args: None
    $ renpy.movie_cutscene("video/probe.mkv")
    scene expression Solid("#882244")
    $ renpy.pause(0.2)
    $ print("MPV_LIFECYCLE_PROBE_OK")
    $ renpy.quit()
