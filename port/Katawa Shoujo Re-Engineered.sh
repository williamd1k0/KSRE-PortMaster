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

GAMEDIR="/$directory/ports/ksre"
CONFDIR="$GAMEDIR/conf"
runtime="renpy_8.3.4"
renpydir="$GAMEDIR/renpy"
gamefiles="$GAMEDIR/game"
PORTEXEC="$renpydir/startRENPY"

mkdir -p "$CONFDIR"
cd "$GAMEDIR" || exit 1

: > "$GAMEDIR/log.txt"
exec > >(tee "$GAMEDIR/log.txt") 2>&1

echo "[KSRE PortMaster] Version: 1.0.1-beta"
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
export PYTHONPATH="$gamefiles/portmaster-packages:$gamefiles/python-packages:$gamefiles${PYTHONPATH:+:$PYTHONPATH}"
export RENPY_DISABLE_JOYSTICK=1
export PM_SCREEN_WIDTH=640
export PM_SCREEN_HEIGHT=480
unset RENPY_LESS_MEMORY

if [ -f "${controlfolder}/libgl_${CFW_NAME}.txt" ]; then
  source "${controlfolder}/libgl_${CFW_NAME}.txt"
else
  source "${controlfolder}/libgl_default.txt"
fi

cleanup() {
  if [[ "${PM_CAN_MOUNT:-Y}" != "N" ]]; then
    $ESUDO umount "$renpydir/game" 2>/dev/null || true
    $ESUDO umount "$renpydir" 2>/dev/null || true
  fi
  pm_finish
}
trap cleanup EXIT

# GPTOKEYB only watches the Ren'Py executable; PortMaster launch arguments must
# NOT be forwarded to startRENPY because it treats its first argument as a base directory.
$GPTOKEYB "$renpydir/lib/py3-linux-aarch64/startRENPY" -c "$GAMEDIR/ksre.gptk" &
pm_platform_helper "$renpydir/lib/py3-linux-aarch64/startRENPY"
"$PORTEXEC"
