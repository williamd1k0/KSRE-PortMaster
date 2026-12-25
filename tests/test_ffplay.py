from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "port/ksre/game/portmaster-packages"))
import pm_video


class FFplayTests(unittest.TestCase):
    def test_backend_modes_and_custom_paths(self):
        env = {"PM_MPV_BIN": sys.executable, "PM_FFPLAY_BIN": "/bin/sh"}
        self.assertEqual(pm_video.find_players(env, "auto"), (sys.executable, "/bin/sh"))
        self.assertEqual(pm_video.find_players(env, "ffplay"), (None, "/bin/sh"))
        self.assertEqual(pm_video.find_players(env, "mpv"), (sys.executable, None))
        self.assertEqual(pm_video.find_players(env, "renpy"), (None, None))
        env["PM_MPV_BIN"] = "/missing/mpv"
        self.assertEqual(pm_video.find_players(env, "auto"), (None, "/bin/sh"))

    def test_mpv_success_or_skip_never_replays_in_ffplay(self):
        for result in (False, True, None, OSError("missing library")):
            with self.subTest(result=result), patch.object(pm_video, "play", side_effect=[result]), \
                    patch.object(pm_video, "play_ffplay", return_value=False) as ff:
                actual = pm_video.play_external("mpv", "ffplay", "movie", [[]], {}, 70,
                                                lambda: False, lambda msg: None, "log")
                self.assertIs(actual, result is True)
                self.assertEqual(ff.called, result is None or isinstance(result, OSError))

    def test_fragmented_stats_and_early_exit(self):
        status = pm_video.FFplayStatus()
        log = []
        status.feed(b"Duration: 00:01:04.50, start: 0\n  1.00 A-V: nan fd=0\r", log.append)
        status.feed(b"  1.10 M-A: 0.01 fd=0\r  1.25 A-", log.append)
        self.assertIsNone(status.outcome(0))
        status.feed(b"V: -0.023 fd=    7 aq=4KB\r", log.append)
        self.assertEqual(status.dropped, 7)
        self.assertIs(status.outcome(0), True)
        status.feed(b" 64.43 M-V:  0.000 fd=  10\r", log.append)
        self.assertIs(status.outcome(0), False)
        self.assertIsNone(status.outcome(1))

    def run_player(self, script, skip=False, env=None):
        with tempfile.TemporaryDirectory() as tmp:
            player = Path(tmp) / "fake ffplay"
            player.write_text("#!/bin/sh\n" + script)
            player.chmod(0o755)
            messages = []
            result = pm_video.play_ffplay(str(player), "/movie with spaces.mp4",
                                          env or {}, 150, lambda: skip, messages.append)
            return result, messages

    def test_options_environment_and_natural_exit(self):
        env = {"PM_FFPLAY_DISPLAY": ":2", "DISPLAY": ":1"}
        for display, settings in ((":0.0", {}), (":1", {"DISPLAY": ":1"}), (":2", env)):
            result, messages = self.run_player(
                'echo "$DISPLAY"\nprintf "%s\\n" "$@"\n'
                'echo "Duration: 00:00:03.00"\necho "2.98 A-V: 0.000 fd=  0"', env=settings)
            self.assertIs(result, False)
            self.assertIn("FFplay: " + display, messages)
            for arg in ("-volume", "100", "-autoexit", "-framedrop", "-fs", "-sync",
                        "audio", "/movie with spaces.mp4"):
                self.assertIn("FFplay: " + arg, messages)
        self.assertEqual(env["DISPLAY"], ":1")

    def test_startup_error_and_controller_skip(self):
        self.assertIsNone(self.run_player('echo "No available video device"; exit 0')[0])
        self.assertIs(self.run_player("exec /bin/sleep 20", skip=True)[0], True)

    def test_stalled_player_terminated(self):
        with patch.object(pm_video, "time") as clock:
            clock.monotonic.side_effect = [0, 16]
            result, messages = self.run_player("exec /bin/sleep 20")
        self.assertIsNone(result)
        self.assertTrue(any("did not advance" in line for line in messages))
