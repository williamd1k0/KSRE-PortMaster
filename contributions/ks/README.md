# Video contribution for Katawa Shoujo Portmaster

Target: [tapj379/Katawa-Shoujo-Portmaster](https://github.com/tapj379/Katawa-Shoujo-Portmaster), base commit `f7b41929c4a89ed929c316829a4b9c758e45a0c3`.

Submitted upstream as [pull request #3](https://github.com/tapj379/Katawa-Shoujo-Portmaster/pull/3).

This package adapts the MPV playback and automatic preparation used by KSRE to the normal KS port. It includes a reviewable patch against that commit and an `overlay` directory for installation/testing. It is **not yet tested on normal KS or the RG35XX**. The user confirmed uninterrupted video playback on an R36S with KSRE 1.3.2; the new conversion/fit code was validated with desktop Ren'Py 8.3.4 and synthetic clips.

## Review / contribute

From a checkout of the target repository at the base commit:

```sh
git apply --check /path/to/ks-video-contribution.patch
git apply /path/to/ks-video-contribution.patch
```

The patch adds video scripts, Python modules, tools and KSRE's tested controller mapping. It changes the launcher to supply local Python paths, preserve system libraries for MPV/FFmpeg, load the mapping with an absolute path, log runtime exits and unmount through an exit trap. KSRE performance/effect, Discord and layout patches are excluded. Existing GL bridge settings are retained.

## Controls (same as KSRE)

| Button | Action |
|---|---|
| A | Confirm / advance dialogue (Enter) |
| B | Back / game menu (Escape) |
| Start | Game menu (Escape) |
| Select | Previous dialogue / rollback (Page Up) |
| X | Hold to skip (Ctrl) |
| Y | Hide/show interface (H) |
| L1 / R1 | Previous / next dialogue (Page Up / Page Down) |
| L2 / R2 | Home / End |
| L3 / R3 | Space / Enter |
| D-pad / left stick | Navigation with repeat |
| Right stick | Mouse pointer |

Both `overlay/katawashoujo.gptk` (the upstream repository's mapping location) and `overlay/katawashoujo/katawashoujo.gptk` (the installed runtime location) are generated from `port/ksre/ksre.gptk`. The launcher explicitly uses the installed file. For an existing 1.5.0 installation, replacing only `ports/katawashoujo/katawashoujo.gptk` updates the controls without changing videos or saves.

## Test locally on the handheld

1. Back up your launcher. Copy `overlay/Katawa Shoujo.sh` into the Ports launcher directory (or `ports_scripts` when used by the firmware).
2. Merge `overlay/katawashoujo/` into the installed `ports/katawashoujo/` folder with the user-supplied game.
3. MPV is required for external playback. FFmpeg with libx264/AAC is required for automatic conversion; if absent, existing loose movies remain playable. No firmware package is installed.
4. Start KS. All pending movies are prepared together before the splash/menu, with an English percentage/bar screen. Subsequent playback opens no preparation dialog. The native 640x480 canvas on R36S preserves source aspect with top/bottom bars for 16:9. MP4, MKV, WebM, OGV and AVI sources inside `game/video` or RPA archives are detected. MPV fits each movie to the display without stretching. Borders baked into original art remain.
5. Test A to confirm/advance, Start to open the game menu, Select to roll back, Y to hide the UI, and navigation. Also test opening logo, each route opening, skip, natural ending, gallery, return to gameplay, sound volume/mute and save/load. Credits using Movie displayables still use Ren'Py. Looped/custom-timed calls and audible simultaneous music also retain the internal path.

Optional PC preparation: `katawashoujo/tools/prepare_videos_mpv.cmd` (Python 3 plus FFmpeg). On Windows, `py -m pip install imageio-ffmpeg` supplies FFmpeg if needed. Keep archives/original backups for source quality. Output files go to `game/video-mpv` and are replaced only after a completed conversion.

Configuration: `PM_VIDEO_BACKEND=renpy` disables the MPV route; `PM_AUTO_PREPARE_VIDEOS=0` disables conversion; `PM_MPV_BIN` / `PM_FFMPEG_BIN` select installed executables. Logs: `katawashoujo/log.txt`, `mpv-video.log`, plus Ren'Py's traceback when present.

## Pull request description

The port currently reports black cutscenes with audio and uses controls that differ from the KSRE handheld port. This adds an optional installed-MPV backend for ordinary cutscenes and aligns the mapping: A confirms/advances, Start opens the game menu, Select rolls back, X skips, and Y hides the interface. The launcher explicitly loads the installed mapping. Ren'Py releases its display/audio devices before MPV starts, then reconstructs them afterward. Startup initialization is completed before the opening handoff to prevent the Ren'Py 8.3.4 `SWDraw` crash on first menu interaction.

Videos can be converted together at startup and cached per file using an installed FFmpeg, preserving source aspect and retaining original game assets. Missing dependencies or conversion failure retain existing playback paths. Validation covers real FFmpeg conversion, cache reuse and cancellation/failure retention, simulated MPV IPC, and desktop renderer/audio lifecycle. Hardware validation for normal KS remains required before acceptance.

No game assets, runtime, converted movies, saves or upstream binaries are bundled. Porting code is under the included MIT license. The upstream launcher snapshot is kept in the KSRE source delivery to reproduce this contribution, not installed as a second launcher.
