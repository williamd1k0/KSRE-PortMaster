#!/bin/bash

XDG_DATA_HOME=${XDG_DATA_HOME:-$HOME/.local/share}

if [ -d "/opt/system/Tools/PortMaster/" ]; then
  controlfolder="/opt/system/Tools/PortMaster"
elif [ -d "/opt/tools/PortMaster/" ]; then
  controlfolder="/opt/tools/PortMaster"
elif [ -d "$XDG_DATA_HOME/PortMaster/" ]; then
  controlfolder="$XDG_DATA_HOME/PortMaster"
else
  controlfolder="/roms/ports/PortMaster"
fi

source "$controlfolder/control.txt"
[ -f "${controlfolder}/mod_${CFW_NAME}.txt" ] && source "${controlfolder}/mod_${CFW_NAME}.txt"
get_controls

# Capture the firmware's libraries before the Ren'Py runtime/GL bridge alters them.
export PM_PLAYER_LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"
export PM_PLAYER_LD_PRELOAD="${LD_PRELOAD:-}"
# auto tries MPV, FFplay, then internal playback. Force with mpv, ffplay or renpy.
export PM_VIDEO_BACKEND="${PM_VIDEO_BACKEND:-auto}"
export PM_AUTO_PREPARE_VIDEOS="${PM_AUTO_PREPARE_VIDEOS:-0}"

# Each startup option inherits the master switch unless explicitly set.
export PM_KSRE_FAST_BOOT="${PM_KSRE_FAST_BOOT:-1}"
export PM_KSRE_DEFER_TRANSLATIONS="${PM_KSRE_DEFER_TRANSLATIONS:-$PM_KSRE_FAST_BOOT}"
export PM_KSRE_LIMIT_PRESPLASH="${PM_KSRE_LIMIT_PRESPLASH:-$PM_KSRE_FAST_BOOT}"
export PM_KSRE_RUNTIME_CACHE="${PM_KSRE_RUNTIME_CACHE:-$PM_KSRE_FAST_BOOT}"
export PM_KSRE_BOOT_GC="${PM_KSRE_BOOT_GC:-$PM_KSRE_FAST_BOOT}"

GAMEDIR="/$directory/ports/ksre"
export PM_PORT_DIR="$GAMEDIR"
CONFDIR="$GAMEDIR/conf"
runtime="renpy_8.3.4"
renpydir="$GAMEDIR/renpy"
gamefiles="$GAMEDIR/game"
PORTEXEC="$renpydir/startRENPY"

mkdir -p "$CONFDIR"
cd "$GAMEDIR" || exit 1

: > "$GAMEDIR/log.txt"
exec > >(tee "$GAMEDIR/log.txt") 2>&1

echo "[KSRE PortMaster] Version: 1.5.0-beta"
echo "[KSRE PortMaster] Runtime: $runtime"
echo "[KSRE PortMaster] Game: $gamefiles"

if [ ! -d "$gamefiles" ] || ! find "$gamefiles" -maxdepth 2 -type f \( -name '*.rpy' -o -name '*.rpyc' -o -name '*.rpa' \) -print -quit 2>/dev/null | grep -q .; then
  pm_message "Missing KSRE game files. Copy the official game folder contents to ports/ksre/game."
  exit 1
fi

if [ ! -f "$controlfolder/libs/${runtime}.squashfs" ]; then
  if [ ! -f "$controlfolder/harbourmaster" ]; then
    pm_message "This port requires an up-to-date PortMaster installation and ${runtime}."
    exit 1
  fi
  $ESUDO "$controlfolder/harbourmaster" --quiet --no-check runtime_check "${runtime}.squashfs"
fi

export XDG_DATA_HOME="$CONFDIR"
bind_directories ~/.renpy/ "$CONFDIR/"

renpy_runtime="$controlfolder/libs/${runtime}.squashfs"
$ESUDO mkdir -p "$renpydir"
$ESUDO umount "$renpydir/game" 2>/dev/null || true
$ESUDO umount "$renpydir" 2>/dev/null || true
$ESUDO mount "$renpy_runtime" "$renpydir" || exit 1
sleep 2
$ESUDO mount --bind "$gamefiles" "$renpydir/game" || {
  $ESUDO umount "$renpydir" 2>/dev/null || true
  exit 1
}

export SDL_GAMECONTROLLERCONFIG="$sdl_controllerconfig"
export PYTHONHOME="$renpydir"
export PYTHONUNBUFFERED=1
export PYTHONFAULTHANDLER=1
export PYTHONPATH="$gamefiles/portmaster-packages:$gamefiles/python-packages:$gamefiles${PYTHONPATH:+:$PYTHONPATH}"
export RENPY_DISABLE_JOYSTICK=1
export RENPY_USE_DRAWABLE_RESOLUTION=1
export RENPY_DRAWABLE_RESOLUTION_TEXT=1
export RENPY_SOUND_BUFSIZE="${RENPY_SOUND_BUFSIZE:-4096}"
export PM_PERFORMANCE_PROFILE="${PM_PERFORMANCE_PROFILE:-1}"
export PM_SCREEN_WIDTH="${DISPLAY_WIDTH:-640}"
export PM_SCREEN_HEIGHT="${DISPLAY_HEIGHT:-480}"
export PM_VIDEO_FPS="${PM_VIDEO_FPS:-12}"
unset RENPY_LESS_MEMORY

echo "[KSRE PortMaster] Display: ${PM_SCREEN_WIDTH}x${PM_SCREEN_HEIGHT}"
echo "[KSRE PortMaster] Performance profile: $PM_PERFORMANCE_PROFILE"
echo "[KSRE PortMaster] Audio buffer: $RENPY_SOUND_BUFSIZE"
echo "[KSRE PortMaster] Internal video redraw: ${PM_VIDEO_FPS} FPS with frame dropping"
echo "[KSRE PortMaster] Video backend: $PM_VIDEO_BACKEND (auto: MPV, FFplay, RenPy)"
echo "[KSRE PortMaster] Automatic video preparation: $PM_AUTO_PREPARE_VIDEOS"
if [ -d "$gamefiles/video-mpv" ]; then
  echo "[KSRE PortMaster] External video cache: video-mpv/ (each movie is checked before playback)"
fi

if [ -f "$gamefiles/video/.portmaster-video-profile-v5.json" ]; then
  echo "[KSRE PortMaster] Internal video profile: R36S safe v5"
elif [ -f "$gamefiles/video/.portmaster-video-profile-v4.json" ]; then
  echo "[KSRE PortMaster] WARNING: old 256x144/15 FPS video profile detected."
  echo "[KSRE PortMaster] Run ksre/tools/prepare_videos.cmd again for stable playback."
elif [ -f "$gamefiles/video/.portmaster-video-profile-v3.json" ]; then
  echo "[KSRE PortMaster] WARNING: old 320x180/15 FPS video profile detected."
  echo "[KSRE PortMaster] Run ksre/tools/prepare_videos.cmd again for stable playback."
elif [ -f "$gamefiles/video/.portmaster-video-profile-v2.json" ]; then
  echo "[KSRE PortMaster] WARNING: old 480x270/20 FPS video profile detected."
  echo "[KSRE PortMaster] Run ksre/tools/prepare_videos.cmd again for stable playback."
elif [ -f "$gamefiles/video/.portmaster-video-profile-v1.json" ]; then
  echo "[KSRE PortMaster] WARNING: old 640x360/30 FPS video profile detected."
  echo "[KSRE PortMaster] Run ksre/tools/prepare_videos.cmd again for stable playback."
else
  echo "[KSRE PortMaster] WARNING: original 1080p VP9 videos may not play on RK3326."
  echo "[KSRE PortMaster] Run ksre/tools/prepare_videos.cmd on a Windows PC."
fi

if [ -f "${controlfolder}/libgl_${CFW_NAME}.txt" ]; then
  source "${controlfolder}/libgl_${CFW_NAME}.txt"
else
  source "${controlfolder}/libgl_default.txt"
fi

echo "[KSRE PortMaster] Renderer request: ${RENPY_RENDERER:-auto}"
echo "[KSRE PortMaster] GL bridge: LIBGL_FB=${LIBGL_FB:-unset} LIBGL_ES=${LIBGL_ES:-unset}"

cleanup() {
  if [[ "${PM_CAN_MOUNT:-Y}" != "N" ]]; then
    $ESUDO umount "$renpydir/game" 2>/dev/null || true
    $ESUDO umount "$renpydir" 2>/dev/null || true
  fi
  pm_finish
}
trap cleanup EXIT

# The mounted engine is read-only. Use its bundled interpreter to cache
# engine imports, falling back to the normal entry point when unavailable.
runtime_bin="$renpydir/lib/py3-linux-aarch64"
watcher="$runtime_bin/startRENPY"
command_line=("$PORTEXEC")
if [[ "$PM_KSRE_RUNTIME_CACHE" == 1 ]]; then
  helper="$GAMEDIR/tools/boot_cache.py"
  cache="$GAMEDIR/engine-cache"
  if [[ -x "$runtime_bin/pythonw" && -r "$renpydir/startRENPY.py" && -r "$helper" ]] &&
     mkdir -p "$cache" && [[ -w "$cache" ]]; then
    watcher="$runtime_bin/pythonw"
    # The early port script adds the game packages after isolated startup.
    unset PYTHONPATH
    command_line=("$watcher" -I "$helper" "$renpydir/startRENPY.py" "$cache")
    echo "[KSRE PortMaster] Engine cache: $cache"
  else
    echo "[KSRE PortMaster] Engine cache unavailable, using startRENPY"
  fi
fi

# Watch the actual engine process. Never forward PortMaster arguments to Ren'Py.
$GPTOKEYB "$watcher" -c "$GAMEDIR/ksre.gptk" &
pm_platform_helper "$watcher"
if "${command_line[@]}"; then
  game_status=0
else
  game_status=$?
fi
echo "[KSRE PortMaster] Ren'Py exit status: $game_status"
exit "$game_status"
