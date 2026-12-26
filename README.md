<p align="center">
  <img src="assets/ksre.png" width="220" alt="Katawa Shoujo: Re-Engineered">
</p>

# Katawa Shoujo: Re-Engineered — PortMaster

Experimental PortMaster adaptation of **Katawa Shoujo: Re-Engineered** for the R36S and similar Linux handhelds.

Current version: **1.5.0-beta** — MPV and FFplay video playback, one-time startup video preparation and R36S performance improvements.

This repository contains only the files needed for the port. **The game itself is not included.**

## Current status

### Working / implemented

- PortMaster launcher using the `renpy_8.3.4` runtime.
- Faster startup with deferred translations, fewer loading bar redraws, cached engine imports and shorter garbage collections.
- R36S controls through GPTOKEYB.
- Three dialogue sizes in Accessibility, with a text box that grows to fit longer passages.
- Offline replacement for Discord Rich Presence (`pypresence`).
- 1920×1080 game layout scaled to a 640×480 physical display instead of opening a Full HD framebuffer.
- Workaround for the `ImageDissolve` / `Expected an image, but got a general displayable` crash seen on the handheld runtime.
- R36S performance profile: 30 FPS cap, 192 MB image cache, smaller prediction window and reduced continuous redraws.
- Lightweight versions of the most expensive cosmetic effects (crowds, rain, snow, petals, dandelions, fireworks, steam and noise).
- PC-side video preparer that converts the official 1920x1080 VP9 movies to a 224x126, 12 FPS MPEG-4/YUV420P safe profile for the RK3326.
- Movie-displayable workaround for the ARM runtime's black fullscreen path, with audio-clock frame dropping and decoded-frame diagnostics in `log.txt`.
- Standalone cutscenes use installed MPV or FFplay. Ren'Py handles ending credits and fallback playback.
- Larger audio buffer to reduce crackling or drop-outs during asset loads.
- Saves kept inside the port folder.
- Launcher argument bug from 1.0.0 fixed: PortMaster controller arguments are no longer forwarded to `startRENPY` as a game directory.

### Still pending

- Full playthrough testing on real hardware.
- Re-enabling every original transition without triggering the Ren'Py handheld crash.
- Verifying every route, menu, save/load case and suspend/resume.
- Official PortMaster submission/acceptance.

## Installation

1. Install or update PortMaster on the handheld.
2. Copy the contents of `port/` to your `roms/ports/` folder. If your firmware uses `ports_scripts` for launchers, also copy the `.sh` launchers there.
3. Copy the contents of the official KSRE `game` folder into:

   `roms/ports/ksre/game/`

4. Launch the game. With firmware FFmpeg (libx264/AAC), all missing/outdated videos are prepared together before the splash/menu. An English “Preparing videos” screen shows overall percentage, a bar and the current file. This first setup can take several minutes. Later launches reuse the cache and playback opens no preparation dialogs. If FFmpeg is unavailable, the screen offers continuing with existing files; the optional PC tool `ksre/tools/prepare_videos_mpv.cmd` also prepares the batch. Keep `tools` installed alongside the game folder.

5. Keep all included `*_portmaster_*.rpy` files, including `000_portmaster_boot.rpy` and `000_portmaster_early.rpy`, and the `tools` and `portmaster-packages` folders.
6. Select **Katawa Shoujo Re-Engineered** from Ports.

If it fails, check `roms/ports/ksre/log.txt` and `traceback.txt`.

## Dialogue size

Open **Accessibility** from the main menu or press **Start** during play and choose **Accessibility**. Move right from the font choices to **Dialogue size** and press **A** to select **Default**, **Large** or **Extra large**. These correspond to approximately 14, 16 and 18 pixels on the R36S. The port starts at Default and remembers the selection across launches.

The size applies to regular dialogue and narration. The box and speaker name move up as needed to fit additional lines. Menus, history, choices, full-page narration and simultaneous two-speaker scenes keep their original sizes. The setting works with the existing font choices. In Simplified Chinese, DejaVu Sans uses KSRE's Chinese font for characters it cannot display.

To add this setting to an existing KSRE 2.0.1 port, copy [006_portmaster_dialogue.rpy](port/ksre/game/006_portmaster_dialogue.rpy) into `roms/ports/ksre/game/` while the game is closed. Keep your saves and game archives in place.

## Startup

The standard launcher enables all four optimizations. The first launch builds a private Python cache in `ksre/engine-cache/`. Later launches reuse it. Switching to a new language may pause briefly while Ren'Py loads its scripts.

If you previously installed separate Fast Boot launchers, remove the old `KSRE Fast Boot*.sh` entries and the old `ksre/game/000_portmaster_boot_*.rpy` files **and their matching `.rpyc` files** before copying the updated port. Keep the new `000_portmaster_boot.rpy` (no suffix after `boot`). The old numbered helpers and engine caches are no longer used. Leave saves, game archives and video caches in place.

Set `PM_KSRE_FAST_BOOT=0` in the launcher environment to disable all four options. Each setting below inherits that switch unless set explicitly to `1` or `0`. These options are independent of `PM_PERFORMANCE_PROFILE`.

| Environment variable | Effect when enabled |
| --- | --- |
| `PM_KSRE_DEFER_TRANSLATIONS` | Load the selected language and defer other translations until needed. |
| `PM_KSRE_LIMIT_PRESPLASH` | Redraw the loading bar at most twice per second plus the final frame. |
| `PM_KSRE_RUNTIME_CACHE` | Cache imported engine modules outside the read-only runtime. |
| `PM_KSRE_BOOT_GC` | Shorten two startup garbage collections and restore normal collection before gameplay. |

See [startup measurements and compatibility notes](docs/startup-research.md) for details.

## Video compatibility

### External playback with MPV and FFplay

The default `PM_VIDEO_BACKEND=auto` tries MPV, then FFplay, then Ren'Py. Set `PM_VIDEO_BACKEND` in the launcher to `ffplay` or `mpv` to choose one external player with Ren'Py fallback, or `renpy` to keep all playback internal. Both external players use the same prepared videos in `game/video-mpv/` and can also play loose files in `game/video/`. Keep the low-resolution MKVs for internal playback.

The port looks for executables in `/usr/bin`, `/usr/local/bin` and `PATH`. Use `PM_FFPLAY_BIN` or `PM_MPV_BIN` for a custom executable path. FFplay inherits the session display. When neither X11 nor Wayland is set, only the FFplay child defaults to `DISPLAY=:0.0`. Set `PM_FFPLAY_DISPLAY` to override it.

FFplay runs fullscreen with audio synchronization, frame dropping and automatic exit. The adapter reads the video clock and dropped-frame count from `-stats`. It stops the player if the video clock never starts within 15 seconds or stalls for 30 seconds. A clean early exit after video starts is treated as a skip. An incompatible stats format can trigger fallback.

To prepare clips on Linux, run `python3 port/ksre/tools/prepare_videos_mpv.py port/ksre/game` from the repository root and copy the resulting `video-mpv/` directory including JSON files. On Windows use `prepare_videos_mpv.cmd`. Both tools work for FFplay too.

### Startup and playback details

Version **1.3.2-beta** fixes the startup crash `cannot unpack non-iterable SWDraw object` after the opening video. The adapter now completes Ren'Py's interface startup before releasing its display. This prevents the main menu from trying to initialize an already-created renderer a second time. The regression was reproduced on desktop Ren'Py 8.3.4 with the startup benchmark disabled, matching the port's performance profile.

Version **1.5.0-beta** prepares the entire batch once at startup, before the splash screen and menu. It checks source/profile/size metadata, converts only pending files, and resumes remaining work after interruption. Cached launches do not open the setup screen. Ordinary movie playback never starts a conversion or loading dialog. The setup UI is English, uses explicit dynamic text expressions (also with Ren'Py substitutions disabled), and has independent styles to avoid inherited game-menu buttons.

Profile v3 encodes to a canvas matching the physical display: **640x480 at 24 FPS on R36S**, H.264 Baseline/AAC. Source content is fitted inside that canvas with square pixels; a 16:9 source occupies 640x360 with top/bottom bars, and 4:3 fills 640x480. This avoids depending on older direct-DRM builds to upscale a smaller encoded frame. No stretching is applied, and black borders baked into the original content remain. Existing v1/v2 caches are regenerated automatically from original backups/archives when available. The decoding cost of the larger canvas still requires device performance validation.

FFmpeg must already supply libx264/AAC. No packages are installed. Missing dependencies or conversion failure show a completion/error message and allow continuing with existing files. Cancellation retains completed clips and the original sources. External videos and metadata are stored in `game/video-mpv`. The PC batch tool uses the same profile and cache. Set `PM_AUTO_PREPARE_VIDEOS=0` to disable startup preparation or `PM_FFMPEG_BIN` to select an installed encoder.

At each ordinary `renpy.movie_cutscene` call, the port checks for an external player, releases Ren'Py's SDL video/ALSA resources, plays the movie externally, then rebuilds the Ren'Py display and audio. The external player controls A/V synchronization. Physical controller buttons skip after an initial release, so the button that triggered a cutscene does not immediately dismiss it. The external player receives movie volume and mute settings without changing system volume.

The adapter detects modern `gpu` and older `opengl` DRM outputs and can fall back to MPV's `drm` output. Version 1.3.1 also checks compiled GPU contexts: some R36S builds provide `vo=gpu` but reject `gpu-context=drm`. Hardware decoding is disabled initially to avoid assuming unavailable Rockchip drivers. Both story cutscenes and the cinema gallery support external playback (the gallery's silent music is paused and resumed). Looped cutscenes, explicit delays, calls requiring audible simultaneous music, and Movie sprites/ending credits still use Ren'Py. Looping background audio is resumed after MPV; one-shot effects are stopped during the handoff.

The port uses players installed on the firmware. Run **KSRE Video Check** from Ports to generate `ksre/video-diagnostics.txt`. See `ksre/log.txt` for the selected backend and `ksre/mpv-video.log` for both players' handoff and playback details. Look for `FFplay active` and `FFplay stopped` for clock progress and dropped frames.

Validation covers conversion, IPC/error handling and repeated renderer/audio reconstruction on desktop Ren'Py 8.3.4. Working playback and the updated setup were reported on R36S. A full playthrough, every route and wider firmware compatibility remain unverified. See [research notes](docs/video-research.md) for the implementations inspected and known limits.

### Internal fallback

The current official KSRE movies are 1920x1080 at 30 FPS using VP9 and Opus. They are valid Ren'Py formats, but decoding Full HD VP9 in software is too expensive for the R36S RK3326; two files also use 10-bit VP9 Profile 2. The usual symptom is a black, frozen or skipped movie while the rest of the game works.

`prepare_videos.cmd` automatically finds loose movies or extracts them from `videos.rpa`. It writes 224x126, 12 FPS, MPEG-4 Part 2/YUV420P overrides to `game/video/`. Ren'Py gives those loose files priority over the originals in the archive, so `videos.rpa` is not changed. Loose original movies are backed up to `game/video-original/`.

The included `004_portmaster_video.rpy` routes cutscenes through a visible `Movie` displayable, since that path has produced images on the R36S while Ren'Py's legacy fullscreen path can remain black. It redraws at 12 FPS and enables real-time frame dropping. Ren'Py 8.3.4 has a five-second decoder-lag cutoff, which is a possible explanation for partial playback; it has not been measured on the affected console. The reduced profile lowers the per-second pixel count by 39% relative to 256x144/15 FPS; this is not a measured CPU speedup. The launcher log reports the first decoded frame and whether decoded surfaces later stop arriving.

For unusually slow RK3326 units, `prepare_videos_emergency.cmd` rebuilds the same movies at 192x108 and 12 FPS. Run the normal preparer first; use the emergency version only if a cutscene still stops before its audio.

The preparer requires Python 3 and FFmpeg on the PC. If FFmpeg is not installed system-wide, install the self-contained Python package and run the preparer again:

`py -m pip install imageio-ffmpeg`

Allow roughly 300 MB of free space while preparing the videos. The first conversion may take several minutes depending on the PC. If you used any profile from port 1.2.1 through 1.2.5, run `prepare_videos.cmd` once more; the tool automatically rebuilds it from the original archive or backup. Later runs detect the completed profile and exit immediately; pass `--force` to `prepare_videos.py` only when a rebuild is needed.

## Controls

| Button | Action |
|---|---|
| A | Confirm |
| B | Back |
| Start | Game menu |
| Select | Previous dialogue / rollback |
| X | Skip / Ctrl |
| Y | Hide interface |
| D-Pad / Left Stick | Navigate |
| Right Stick | Mouse cursor |
| L1 / R1 | Page Up / Page Down |

## Development and packaging

Run `py -3 -m unittest discover -s tests -v`. The conversion tests require FFmpeg with libx264/AAC; on Windows `py -m pip install imageio-ffmpeg` provides a compatible executable. The desktop Ren'Py 8.3.4 harness in `tests/runtime_probe.rpy` exercises startup and renderer/audio restoration with simulated MPV or real FFplay (`PM_VIDEO_BACKEND=ffplay`).

For the dialogue test, use the [desktop setup](docs/startup-research.md#verification) with a fresh temporary home and an empty game save directory. Copy [dialogue_probe.rpy](tests/dialogue_probe.rpy) into the isolated game folder in place of the startup probe. Launch once with the default environment and again with `PM_EXPECT_DIALOGUE_SIZE=54` using the same save folders. Both runs should print `DIALOGUE_PROBE passed`. The probe exercises directional navigation, persistence and wrapping in all three fonts, then exits.

On Windows with Git Bash and WinRAR installed, run `py -3 scripts/build_deliveries.py <output-directory>` to create and verify clean source, KSRE installation and normal-KS contribution RARs. Use a new output directory; existing archive names are not overwritten. Game assets, runtimes, videos, saves, logs and generated Python/Ren'Py caches are excluded from the source delivery. Keep generated output outside the repository or inside the ignored `outputs` directory.

The separate normal-KS video and control adaptation is tracked in [upstream pull request #3](https://github.com/tapj379/Katawa-Shoujo-Portmaster/pull/3). Its source snapshots and packaging instructions are in [contributions/ks](contributions/ks/README.md).

## Credits

- **Katawa Shoujo: Re-Engineered:** Fleeting Heartbeat Studios
- **Katawa Shoujo:** Four Leaf Studios
- **PortMaster:** PortsMaster project
- **Port:** SilverPsycho

The KSRE icon shown above comes from the upstream KSRE project and is included unmodified. Game code and assets retain their original licenses.
