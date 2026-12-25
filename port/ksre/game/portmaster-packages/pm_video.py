"""External MPV and FFplay cutscenes. No Ren'Py imports required."""
import json
import os
import re
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path


def player_environment(environ):
    env = dict(environ)
    # startRENPY adds its own Python/SDL/GL libraries. System players must use
    # the environment captured by the launcher BEFORE mounting the runtime.
    for name in ("PYTHONHOME", "PYTHONPATH", "LD_LIBRARY_PATH", "LD_PRELOAD"):
        env.pop(name, None)
    for name in ("LD_LIBRARY_PATH", "LD_PRELOAD"):
        original = environ.get("PM_PLAYER_" + name)
        if original:
            env[name] = original
    return env


def find_player(environ, name="mpv"):
    explicit = environ.get("PM_" + name.upper() + "_BIN")
    if explicit:
        return explicit if os.path.isfile(explicit) and os.access(explicit, os.X_OK) else None
    for candidate in ("/usr/bin/" + name, "/usr/local/bin/" + name,
                      shutil.which(name, path=environ.get("PATH"))):
        if candidate and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def find_players(environ, mode):
    mpv = find_player(environ) if mode in ("auto", "mpv") else None
    ffplay = find_player(environ, "ffplay") if mode in ("auto", "ffplay") else None
    return mpv, ffplay


def find_movie(game_directory, filename):
    """Both players prefer the prepared MP4, then loose MKV. No URLs/tags."""
    if not isinstance(filename, str) or "\\" in filename or "<" in filename:
        return None
    relative = Path(filename)
    if relative.is_absolute() or ".." in relative.parts or len(relative.parts) < 2 or relative.parts[0] != "video":
        return None
    root = Path(game_directory).resolve()
    options = [root / "video-mpv" / Path(*relative.parts[1:]).with_suffix(".mp4"), root / relative]
    for path in options:
        resolved = path.resolve()
        if root in resolved.parents and resolved.is_file():
            return str(resolved)
    return None


def output_modes(player, env, log=lambda message: None):
    def choices(option):
        try:
            result = subprocess.run([player, "--no-config", option + "=help"], env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    timeout=5, universal_newlines=True)
            names = set(re.findall(r"^\s+([a-zA-Z0-9_-]+)(?:\s|$)", result.stdout, re.M))
            log("MPV %s choices: %s" % (option, ", ".join(sorted(names)) or "none"))
            return names
        except (OSError, subprocess.TimeoutExpired) as exc:
            log("MPV %s probe failed: %s" % (option, exc))
            return set()

    available = choices("--vo")
    if env.get("DISPLAY") or env.get("WAYLAND_DISPLAY"):
        return [[]]
    modes = []
    # A build can include vo=gpu without the DRM/EGL context (seen on R36S).
    # Query the compiled contexts before passing a value MPV will reject.
    if "gpu" in available and "drm" in choices("--gpu-context"):
        modes.append(["--vo=gpu", "--gpu-context=drm", "--gpu-api=opengl"])
    if "opengl" in available and "drm" in choices("--opengl-backend"):
        modes.append(["--vo=opengl", "--opengl-backend=drm"])
    if "drm" in available:
        modes.append(["--vo=drm"])
    return modes


def command(player, movie, ipc_path, mode, volume):
    # stdout/stderr go to a file. terminal=no would silence the diagnostic log.
    return [player, "--no-config", "--terminal=yes", "--quiet", "--msg-color=no", "--fullscreen",
            "--keepaspect=yes", "--monitorpixelaspect=1", "--video-unscaled=no", "--panscan=0",
            "--video-zoom=0", "--video-pan-x=0", "--video-pan-y=0",
            "--no-osc", "--osd-level=0", "--input-default-bindings=no",
            "--input-terminal=no", "--keep-open=no", "--idle=no",
            "--audio-display=no", "--pause=yes", "--hwdec=no", "--framedrop=vo",
            "--video-sync=audio", "--volume=%s" % max(0, min(100, volume)),
            "--input-ipc-server=" + ipc_path] + mode + ["--", movie]


class PlaybackState:
    def __init__(self):
        self.video = False
        self.position = None
        self.end_reason = None
        self.error = None
        self.parameters = None
        self.display = None

    def accept(self, message):
        if message.get("event") == "property-change":
            if message.get("name") == "video-out-params" and message.get("data"):
                self.video = True
                self.parameters = message["data"]
            if message.get("name") == "osd-dimensions" and message.get("data"):
                self.display = message["data"]
            if message.get("name") == "time-pos" and isinstance(message.get("data"), (int, float)):
                self.position = message["data"]
        if message.get("event") == "end-file":
            self.end_reason = message.get("reason")
            self.error = message.get("file_error") or message.get("error")

    def outcome(self, returncode, skipped):
        if skipped:
            return True
        if returncode == 0 and self.video and self.end_reason == "eof":
            return False
        return None


def stop_process(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=2)


def play(player, movie, modes, env, volume, poll_skip, log, log_file):
    """Return False=EOF, True=user skipped, None=failed (use Ren'Py fallback).

    MPV owns the audio clock; Python only supervises exit, input and failures.
    A zero exit code alone is insufficient: require video and end-file EOF.
    """
    with tempfile.TemporaryDirectory(prefix="ksre-mpv-") as temp_dir:
        for attempt, mode in enumerate(modes):
            ipc_path = os.path.join(temp_dir, "ipc%d" % attempt)
            state = PlaybackState()
            connection = None
            skipped = False
            buffer = b""
            started = time.monotonic()
            last_progress = started
            last_position = None
            next_report = 0.0
            geometry_logged = False
            log("MPV opening %s using %s" % (movie, " ".join(mode) or "desktop auto"))
            with open(log_file, "ab", buffering=0) as output:
                output.write(("\nMPV attempt: %s\n" % mode).encode("utf-8"))
                process = subprocess.Popen(command(player, movie, ipc_path, mode, volume),
                                           env=env, stdin=subprocess.DEVNULL,
                                           stdout=output, stderr=subprocess.STDOUT)
                try:
                    while True:
                        now = time.monotonic()
                        if connection is None:
                            candidate = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                            candidate.settimeout(0.05)
                            try:
                                candidate.connect(ipc_path)
                                for index, prop in enumerate(("time-pos", "video-out-params", "osd-dimensions")):
                                    candidate.sendall((json.dumps({"command": ["observe_property", index, prop]}) + "\n").encode())
                                # Start paused so even short movies cannot finish
                                # before we subscribe to the EOF event.
                                candidate.sendall((json.dumps({"command": ["set_property", "pause", False]}) + "\n").encode())
                                candidate.setblocking(False)
                                connection = candidate
                                log("MPV IPC connected; playback unpaused")
                            except (OSError, socket.timeout):
                                candidate.close()
                        if connection is not None:
                            try:
                                chunk = connection.recv(65536)
                                buffer += chunk
                                while b"\n" in buffer:
                                    line, buffer = buffer.split(b"\n", 1)
                                    state.accept(json.loads(line.decode("utf-8")))
                                if len(buffer) > 1024 * 1024:
                                    raise ValueError("MPV IPC message too large")
                            except (BlockingIOError, socket.timeout):
                                pass
                        if state.position is not None and state.position != last_position:
                            last_position = state.position
                            last_progress = now
                            if state.video and state.position >= next_report:
                                log("MPV video active at %.1fs" % state.position)
                                next_report = state.position + 15.0
                        if not geometry_logged and state.parameters and state.display:
                            log("MPV geometry: video=%s screen=%s" % (state.parameters, state.display))
                            geometry_logged = True
                        if process.poll() is not None:
                            break
                        if poll_skip():
                            skipped = True
                            if connection is not None:
                                try:
                                    connection.sendall(b'{"command":["quit",0]}\n')
                                except OSError:
                                    pass
                            stop_process(process)
                            break
                        if not state.video and now - started > 15:
                            log("MPV did not initialize video within 15s")
                            break
                        if now - last_progress > 30:
                            log("MPV playback clock stalled for 30s")
                            break
                        time.sleep(0.02)
                except Exception as exc:
                    log("MPV supervision failed: %s: %s" % (type(exc).__name__, exc))
                    raise
                finally:
                    stop_process(process)
                    log("MPV process stopped: exit=%s" % process.returncode)
                    if connection is not None:
                        connection.close()
                outcome = state.outcome(process.returncode, skipped)
                log("MPV result: exit=%s reason=%s video=%s skipped=%s error=%s" % (
                    process.returncode, state.end_reason, state.video, skipped, state.error))
                if outcome is not None:
                    return outcome
                # Don't replay the beginning through every VO after a mid-movie failure.
                if state.video and state.position is not None and state.position > 2:
                    break
    return None


class FFplayStatus:
    """Parse FFplay's carriage-return status lines without writing each tick to SD."""
    # A numeric A-V or M-V delta requires a video clock. M-A is audio only.
    clock = re.compile(rb"(-?\d+\.\d+)\s+[AM]-V:\s*(-?\d+\.\d+)\s+fd=\s*(\d+)")
    duration_line = re.compile(rb"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")

    def __init__(self):
        self.buffer = b""
        self.position = None
        self.duration = None
        self.dropped = 0
        self.next_report = 0

    def feed(self, chunk, log):
        lines = (self.buffer + chunk).replace(b"\r", b"\n").split(b"\n")
        self.buffer = lines.pop()[-4096:]
        for line in lines:
            match = self.clock.search(line)
            if match:
                self.position = float(match[1])
                self.dropped = int(match[3])
                if self.position >= self.next_report:
                    log("FFplay active at %.2fs, clock delta %.3fs, dropped=%d" %
                        (self.position, float(match[2]), self.dropped))
                    self.next_report = self.position + 15
            elif line.strip() and b"fd=" not in line and b"\x1b[2K" not in line:
                # Suppress container tags, keeping stream details and errors.
                if line.strip().startswith((b"Metadata:", b"major_brand", b"minor_version",
                                            b"compatible_brands", b"encoder ", b"handler_name")):
                    continue
                duration = self.duration_line.search(line)
                if duration:
                    self.duration = sum(float(v) * factor for v, factor in
                                        zip(duration.groups(), (3600, 60, 1)))
                log("FFplay: " + line[:512].decode("utf-8", "replace").strip())

    def outcome(self, returncode):
        # Even an unreadable file may yield exit 0. Require actual video.
        if returncode != 0 or self.position is None:
            return None
        # FFplay also exits cleanly on Escape/q from the controller mapper.
        return self.duration is not None and self.position + 0.5 < self.duration


def play_ffplay(player, movie, env, volume, poll_skip, log):
    """Return the same skip/EOF/failure result as play(), without MPV IPC."""
    env = dict(env)
    display = env.get("PM_FFPLAY_DISPLAY")
    if display:
        env["DISPLAY"] = display
    elif not env.get("DISPLAY") and not env.get("WAYLAND_DISPLAY"):
        env["DISPLAY"] = ":0.0"
    args = [player, "-hide_banner", "-fs", "-autoexit", "-sync", "audio",
            "-framedrop", "-stats", "-volume", str(max(0, min(100, round(volume)))), movie]
    log("FFplay opening %s (DISPLAY=%s SDL_VIDEODRIVER=%s)" %
        (movie, env.get("DISPLAY"), env.get("SDL_VIDEODRIVER")))
    state = FFplayStatus()
    last_progress = time.monotonic()
    process = subprocess.Popen(args, env=env, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        # Never wait for a full line while the controller needs polling.
        fd = process.stdout.fileno()
        os.set_blocking(fd, False)
        while True:
            exited = process.poll() is not None
            try:
                chunk = os.read(fd, 65536)
            except BlockingIOError:
                chunk = b""
            if chunk:
                previous = state.position
                state.feed(chunk, log)
                if previous != state.position:
                    last_progress = time.monotonic()
                if exited:
                    continue  # Drain the final status before deciding the outcome.
            if exited:
                state.feed(b"\n", log)
                return state.outcome(process.returncode)
            if poll_skip():
                log("FFplay skipped by controller")
                return True
            limit = 15 if state.position is None else 30
            if time.monotonic() - last_progress > limit:
                log("FFplay video clock did not advance for %ds" % limit)
                return None
            time.sleep(0.02)
    finally:
        stop_process(process)
        process.stdout.close()
        log("FFplay stopped: exit=%s position=%s duration=%s dropped=%d" %
            (process.returncode, state.position, state.duration, state.dropped))


def play_external(mpv, ffplay, movie, modes, env, volume, poll_skip, log, log_file):
    """Try available players during a single Ren'Py display/audio handoff."""
    if mpv and modes:
        try:
            result = play(mpv, movie, modes, env, volume, poll_skip, log, log_file)
            if result is not None:
                return result
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            log("MPV failed: %s" % exc)
    if ffplay:
        return play_ffplay(ffplay, movie, env, volume, poll_skip, log)
    return None
