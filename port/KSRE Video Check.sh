#!/bin/bash
# Read-only firmware diagnostics. Writes only ksre/video-diagnostics.txt.
portdir="$(cd -- "$(dirname -- "$0")" && pwd)/ksre"
if [ ! -d "$portdir" ]; then
  exit 1
fi
exec > >(tee "$portdir/video-diagnostics.txt") 2>&1
echo 'KSRE video diagnostics 1.5.0-beta'
uname -a
for info in /etc/os-release /etc/arkos-release; do
  if [ -r "$info" ]; then cat "$info"; fi
done
echo "DISPLAY=${DISPLAY:-unset} WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-unset}"
echo "SDL_VIDEODRIVER=${SDL_VIDEODRIVER:-unset}"
echo "LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-unset}"
ls -l /dev/dri /dev/fb0 /dev/input/js* 2>/dev/null
player="${PM_MPV_BIN:-}"
if [ -z "$player" ]; then player="$(command -v mpv 2>/dev/null)"; fi
if [ -n "$player" ] && [ -x "$player" ]; then
  echo "MPV=$player"
  timeout 5 "$player" --version
  timeout 5 "$player" --no-config --vo=help
  timeout 5 "$player" --no-config --gpu-context=help
  timeout 5 "$player" --no-config --opengl-backend=help
  timeout 5 "$player" --no-config --ao=help
else
  echo 'MPV NOT FOUND.'
fi
ffplayer="${PM_FFPLAY_BIN:-$(command -v ffplay 2>/dev/null)}"
if [ -n "$ffplayer" ] && [ -x "$ffplayer" ]; then
  echo "FFPLAY=$ffplayer"
  echo "PM_FFPLAY_DISPLAY=${PM_FFPLAY_DISPLAY:-unset}"
  timeout 5 "$ffplayer" -version
  timeout 5 "$ffplayer" -hide_banner -decoders 2>&1 | grep -E ' h264 | aac | mpeg4 '
else
  echo 'FFPLAY NOT FOUND.'
fi
encoder="${PM_FFMPEG_BIN:-$(command -v ffmpeg 2>/dev/null)}"
if [ -n "$encoder" ] && [ -x "$encoder" ]; then
  echo "FFMPEG=$encoder"
  timeout 5 "$encoder" -hide_banner -version
  timeout 5 "$encoder" -hide_banner -encoders 2>&1 | grep -E 'libx264| aac '
else
  echo 'FFMPEG NOT FOUND: automatic conversion needs FFmpeg; existing videos remain playable.'
fi
for profile in "$portdir/game/video-mpv/profile.json" "$portdir/game/video-mpv/4ls.mp4.json" "$portdir/game/video/.portmaster-video-profile-v5.json"; do
  if [ -r "$profile" ]; then cat "$profile"; fi
done
echo 'Report saved in ksre/video-diagnostics.txt'
sleep 3
