import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "port/ksre/game/portmaster-packages"))
import pm_video


class PlayerTests(unittest.TestCase):
    def test_child_uses_firmware_libraries_not_runtime(self):
        env = pm_video.player_environment({"PYTHONHOME": "runtime", "PYTHONPATH": "bad",
              "LD_LIBRARY_PATH": "runtime/lib", "LD_PRELOAD": "libGL4ES.so",
              "PM_PLAYER_LD_LIBRARY_PATH": "/firmware/lib", "DISPLAY": ":0"})
        self.assertNotIn("PYTHONHOME", env)
        self.assertNotIn("PYTHONPATH", env)
        self.assertNotIn("LD_PRELOAD", env)
        self.assertEqual(env["LD_LIBRARY_PATH"], "/firmware/lib")
        self.assertEqual(env["DISPLAY"], ":0")

    def test_external_assets_take_priority_and_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            game = Path(tmp)
            (game / "video").mkdir()
            (game / "video-mpv").mkdir()
            fallback = game / "video/intro.mkv"
            fallback.touch()
            self.assertEqual(pm_video.find_movie(game, "video/intro.mkv"), str(fallback))
            preferred = game / "video-mpv/intro.mp4"
            preferred.touch()
            self.assertEqual(pm_video.find_movie(game, "video/intro.mkv"), str(preferred))
            for bad in ("video", "video/.", "../secret", "video/../../secret", "https://example.com/x", "<from 1>video/x.mkv"):
                self.assertIsNone(pm_video.find_movie(game, bad))

    def test_success_requires_video_and_eof_not_just_exit_zero(self):
        state = pm_video.PlaybackState()
        self.assertIsNone(state.outcome(0, False))
        state.accept({"event": "end-file", "reason": "eof"})
        self.assertIsNone(state.outcome(0, False))
        state.accept({"event": "property-change", "name": "video-out-params", "data": {"w": 480}})
        self.assertIs(state.outcome(0, False), False)
        self.assertIsNone(state.outcome(2, False))
        self.assertIs(state.outcome(0, True), True)
        state.accept({"event": "end-file", "reason": "error", "file_error": "decoder"})
        self.assertIsNone(state.outcome(0, False))

    def test_old_and_new_mpv_drm_outputs(self):
        def probe(args, **kwargs):
            help_text = {"--vo=help": "Available video outputs:\n  gpu GPU\n  opengl OpenGL\n  drm Direct Rendering\n",
                         "--gpu-context=help": "GPU contexts (APIs):\n    auto (autodetect)\n    drm (opengl)\n",
                         "--opengl-backend=help": "OpenGL windowing backends:\n    drm\n"}
            return type("Result", (), {"stdout": help_text[args[-1]]})()
        with patch.object(pm_video.subprocess, "run", side_effect=probe):
            modes = pm_video.output_modes("mpv", {})
            self.assertEqual([m[0] for m in modes], ["--vo=gpu", "--vo=opengl", "--vo=drm"])
            self.assertEqual(pm_video.output_modes("mpv", {"DISPLAY": ":0"}), [[]])

    def test_r36s_gpu_without_drm_context_uses_direct_drm(self):
        # Reproduces the user's failure: vo=gpu exists but gpu-context=drm
        # is not compiled in. vo=drm is a separate output and remains usable.
        responses = [
            "Available video outputs:\n  gpu Shader-based GPU Renderer\n  drm Direct Rendering Manager\n",
            "GPU contexts (APIs):\n    auto (autodetect)\n    x11 (opengl)\n    wayland (opengl)\n"]
        results = [type("Result", (), {"stdout": value})() for value in responses]
        with patch.object(pm_video.subprocess, "run", side_effect=results):
            self.assertEqual(pm_video.output_modes("mpv", {}), [["--vo=drm"]])

    def test_context_probe_timeout_keeps_direct_drm_available(self):
        result = type("Result", (), {"stdout": "  gpu GPU\n  drm Direct Rendering\n"})()
        with patch.object(pm_video.subprocess, "run", side_effect=[
                result, pm_video.subprocess.TimeoutExpired("mpv", 5)]):
            self.assertEqual(pm_video.output_modes("mpv", {}), [["--vo=drm"]])

    def test_command_pauses_until_observers_and_handles_spaces(self):
        args = pm_video.command("/usr/bin/mpv", "/roms/my game/video.mp4", "/tmp/ipc", ["--vo=drm"], 150)
        self.assertIn("--pause=yes", args)
        self.assertIn("--volume=100", args)
        self.assertIn("--terminal=yes", args)
        self.assertIn("--input-terminal=no", args)
        self.assertIn("--video-unscaled=no", args)
        self.assertIn("--keepaspect=yes", args)
        self.assertEqual(args[-2:], ["--", "/roms/my game/video.mp4"])

    def test_ipc_lifecycle_reads_fragmented_eof_and_reaps_process(self):
        # A socket pair simulates MPV's real newline-delimited IPC protocol.
        client, server = socket.socketpair()
        finished = threading.Event()
        class Process:
            returncode = None
            def poll(self):
                if finished.is_set():
                    self.returncode = 0
                return self.returncode
            def terminate(self):
                self.returncode = -15
            def wait(self, timeout=None):
                return self.returncode
        process = Process()
        class Connection:
            def settimeout(self, value): client.settimeout(value)
            def connect(self, path): pass
            def sendall(self, data): client.sendall(data)
            def setblocking(self, value): client.setblocking(value)
            def recv(self, size):
                data = client.recv(size)
                if b'"reason": "eof"' in data:
                    finished.set()
                return data
            def close(self): client.close()
        def peer():
            try:
                data = b""
                while b'"pause", false' not in data:
                    data += server.recv(4096)
                messages = [
                    {"event": "property-change", "name": "video-out-params", "data": {"w": 480}},
                    {"event": "property-change", "name": "time-pos", "data": 77.67},
                    {"event": "end-file", "reason": "eof"}]
                payload = b"".join((json.dumps(m) + "\n").encode() for m in messages)
                server.sendall(payload[:5])
                server.sendall(payload[5:])
            finally:
                server.close()
        worker = threading.Thread(target=peer, daemon=True)
        worker.start()
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(pm_video.subprocess, "Popen", return_value=process), \
             patch.object(pm_video.socket, "AF_UNIX", 1, create=True), \
             patch.object(pm_video.socket, "socket", return_value=Connection()):
            outcome = pm_video.play("mpv", "movie", [[]], {}, 50, lambda: False,
                                    lambda msg: None, os.path.join(tmp, "mpv.log"))
        worker.join(timeout=2)
        self.assertIs(outcome, False)
        self.assertEqual(process.returncode, 0)
        self.assertFalse(worker.is_alive())


if __name__ == "__main__":
    unittest.main()
