"""Build clean source, KSRE install and normal-KS contribution RAR packages."""
import argparse
import difflib
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BASE = "f7b41929c4a89ed929c316829a4b9c758e45a0c3"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def clean_files():
    names = subprocess.check_output(["git", "ls-files", "-z", "--cached", "--others",
                                     "--exclude-standard"], cwd=ROOT, text=True).split("\0")
    return sorted({n for n in names if n and (ROOT / n).is_file()})


def copy_files(names, target, strip=""):
    for name in names:
        if not name.startswith(strip):
            continue
        relative = name[len(strip):]
        path = target / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        data = (ROOT / name).read_bytes()
        if Path(name).suffix in {".sh", ".py", ".rpy", ".md", ".gptk"}:
            data = data.replace(b"\r\n", b"\n")
        path.write_bytes(data)


def ks_contribution(target):
    upstream = (ROOT / "contributions/ks/upstream-launcher.sh").read_text(encoding="utf-8")
    launcher = upstream.replace('get_controls\n', '''get_controls
export PM_PLAYER_LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"
export PM_PLAYER_LD_PRELOAD="${LD_PRELOAD:-}"
export PM_VIDEO_BACKEND="${PM_VIDEO_BACKEND:-auto}"
export PM_AUTO_PREPARE_VIDEOS="${PM_AUTO_PREPARE_VIDEOS:-1}"
''', 1)
    launcher = launcher.replace('cd $GAMEDIR', '''cd "$GAMEDIR" || exit 1
export PM_PORT_DIR="$GAMEDIR"
export PYTHONUNBUFFERED=1
export PYTHONFAULTHANDLER=1''')
    launcher = launcher.replace('$ESUDO umount "$renpy_runtime"', '$ESUDO umount "$renpydir"')
    launcher = launcher.replace('$ESUDO mount "$renpy_runtime" "$renpydir"', '$ESUDO mount "$renpy_runtime" "$renpydir" || exit 1')
    launcher = launcher.replace('$ESUDO mount --bind "$gamefiles" "$renpydir/game"', '''cleanup() {
  if [[ "${PM_CAN_MOUNT:-Y}" != "N" ]]; then
    $ESUDO umount "$renpydir/game" 2>/dev/null || true
    $ESUDO umount "$renpydir" 2>/dev/null || true
  fi
  pm_finish
}
trap cleanup EXIT
$ESUDO mount --bind "$gamefiles" "$renpydir/game" || exit 1''')
    launcher = launcher.replace('export PYTHONPATH=$GAMEDIR/renpy/lib/python3.9',
        'export PYTHONPATH="$gamefiles/portmaster-packages:$gamefiles/python-packages:$gamefiles${PYTHONPATH:+:$PYTHONPATH}"')
    launcher = launcher.replace('-c "katawashoujo.gptk"', '-c "$GAMEDIR/katawashoujo.gptk"')
    launcher = launcher[:launcher.index('bash "./$PORTEXEC"')]+'''if bash "./$PORTEXEC"; then
  game_status=0
else
  game_status=$?
fi
echo "[KS Video] Ren'Py exit status: $game_status"
exit "$game_status"
'''
    overlay = target / "overlay"
    write(overlay / "Katawa Shoujo.sh", launcher)
    # One source of truth: use exactly the controls already tested in KSRE.
    controls = (ROOT / "port/ksre/ksre.gptk").read_text(encoding="utf-8")
    write(overlay / "katawashoujo.gptk", controls)
    write(overlay / "katawashoujo/katawashoujo.gptk", controls)
    write(overlay / "katawashoujo/VIDEO-CONTROLS.md", '''# Optional MPV videos and handheld controls

Copy the `katawashoujo` directory into your installed Ports directory, merging
it with the user-supplied game. Copy the game launcher to your firmware's Ports
launcher directory (or ports_scripts). The root katawashoujo.gptk is also
provided for the original package layout; the launcher explicitly loads
ports/katawashoujo/katawashoujo.gptk.

Controls match KSRE: A confirms/advances, B and Start open/back out of the game
menu, Select and L1 roll back, R1 advances history, X holds Ctrl to skip, Y
hides/shows the UI. D-pad/left stick navigate with repeat; right stick moves
the mouse. L2/R2 send Home/End; L3/R3 send Space/Enter.

MPV must already be installed for external cutscenes. An installed FFmpeg
with libx264/AAC prepares all pending videos together before the splash/menu.
The English progress screen shows a percentage and allows continuing with
existing files. Cached launches and cutscenes do not open preparation dialogs.
The R36S profile uses a 640x480 canvas at 24 FPS, preserving source proportions.
16:9 content uses the full width with top/bottom bars. Original sources remain.

Optional PC batch: tools/prepare_videos_mpv.cmd (Python 3 plus FFmpeg).
Set PM_AUTO_PREPARE_VIDEOS=0 to disable preparation, PM_VIDEO_BACKEND=renpy
for the internal player, or PM_MPV_BIN / PM_FFMPEG_BIN for custom executables.
Logs: log.txt and mpv-video.log, plus Ren'Py's traceback.txt when present.

The MPV route was confirmed by the user in KSRE on R36S. The adapter and
mapping for normal KS still require controller/playthrough testing before
acceptance. Movie displayables/credits and custom-timed/looped calls retain
Ren'Py playback. See PORTING-LICENSE.txt for the new porting code's MIT license.
''')
    write(overlay / "katawashoujo/PORTING-LICENSE.txt", (ROOT / "LICENSE").read_text(encoding="utf-8"))
    game = overlay / "katawashoujo/game"
    write(game / "000_portmaster_video_paths.rpy", '''python early:
    import os
    import sys
    _pm_package_dir = os.path.join(renpy.config.gamedir, "portmaster-packages")
    if _pm_package_dir not in sys.path:
        sys.path.insert(0, _pm_package_dir)
''')
    for filename in ("004_portmaster_video.rpy", "005_portmaster_mpv.rpy"):
        write(game / filename, (ROOT / "port/ksre/game" / filename).read_text(encoding="utf-8").replace("KSRE PortMaster", "KS PortMaster"))
    for filename in ("pm_video.py", "pm_prepare.py"):
        write(game / "portmaster-packages" / filename, (ROOT / "port/ksre/game/portmaster-packages" / filename).read_text())
    for filename in ("prepare_videos.py", "mpv_prepare_core.py", "prepare_videos_mpv.py", "prepare_videos_mpv.cmd"):
        write(overlay / "katawashoujo/tools" / filename, (ROOT / "port/ksre/tools" / filename).read_text(encoding="utf-8"))
    for file in ("README.md",):
        shutil.copy2(ROOT / "contributions/ks" / file, target / file)
    shutil.copy2(ROOT / "LICENSE", target / "LICENSE")
    patch = []
    for path in sorted(overlay.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(overlay).as_posix()
        before = upstream if name == "Katawa Shoujo.sh" else (
            (ROOT / "contributions/ks/upstream-katawashoujo.gptk").read_text(encoding="utf-8")
            if name == "katawashoujo.gptk" else "")
        after = path.read_text(encoding="utf-8")
        patch.append('diff --git "a/%s" "b/%s"\n' % (name, name))
        if not before:
            patch.append('new file mode %s\n' % ("100755" if name.endswith(".sh") else "100644"))
        for line in difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                fromfile='"a/%s"' % name if before else "/dev/null", tofile='"b/%s"' % name):
            if line.endswith("\n"):
                patch.append(line)
            else:
                patch.append(line + "\n\\ No newline at end of file\n")
    write(target / "ks-video-contribution.patch", "".join(patch))
    # Validate against a fresh minimal checkout of the exact upstream files.
    with tempfile.TemporaryDirectory(prefix="ks-patch-check-") as directory:
        check = Path(directory)
        write(check / "Katawa Shoujo.sh", upstream)
        write(check / "katawashoujo.gptk", (ROOT / "contributions/ks/upstream-katawashoujo.gptk").read_text(encoding="utf-8"))
        subprocess.run(["git", "init", "-q", str(check)], check=True)
        subprocess.run(["git", "config", "core.autocrlf", "false"], cwd=check, check=True)
        subprocess.run(["git", "apply", "--check", str(target / "ks-video-contribution.patch")], cwd=check, check=True)
        subprocess.run(["git", "apply", str(target / "ks-video-contribution.patch")], cwd=check, check=True)
        for path in overlay.rglob("*"):
            if path.is_file():
                assert (check / path.relative_to(overlay)).read_bytes() == path.read_bytes(), path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--rar", type=Path, default=Path("C:/Program Files/WinRAR/Rar.exe"))
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    names = clean_files()
    assert not any(n.endswith((".pyc", ".rpyc", ".rpa", ".mp4", ".mkv", ".log", ".rar")) or "__pycache__" in n for n in names)
    with tempfile.TemporaryDirectory(prefix="ksre-deliveries-") as directory:
        staging = Path(directory)
        source = staging / "KSRE-PortMaster"
        install = staging / "KSRE-1.5.0-instalar"
        contribution = staging / "KS-video-contribucion"
        copy_files(names, source)
        copy_files(names, install, strip="port/")
        contribution.mkdir()
        ks_contribution(contribution)
        bash = "C:/Program Files/Git/bin/bash.exe"
        for root in (source, install, contribution):
            for path in root.rglob("*.sh"):
                subprocess.run([bash, "-n", str(path)], check=True)
        for root, filename in ((source, "KSRE-repo-limpio-1.5.0.rar"),
                               (install, "KSRE-instalar-1.5.0.rar"),
                               (contribution, "KS-contribucion-videos-1.5.0.rar")):
            archive = output / filename
            if archive.exists():
                raise FileExistsError(archive)
            subprocess.run([str(args.rar), "a", "-r", "-m5", "-idq", str(archive), root.name], cwd=staging, check=True)
            subprocess.run([str(args.rar), "t", "-idq", str(archive)], check=True)
            print(str(archive), archive.stat().st_size, "bytes", flush=True)


if __name__ == "__main__":
    main()
