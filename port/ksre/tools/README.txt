Video preparation 1.5.0
=======================
The game prepares all pending clips together before splash/menu with an English
percentage/bar screen. Cached starts and later cutscenes open no setup screen.
Completed clips survive cancellation and are reused on the next launch.

Optional PC batch for MPV and FFplay: prepare_videos_mpv.cmd
Requires Python 3 and FFmpeg (py -m pip install imageio-ffmpeg on Windows).
Both PC and handheld use profile v3: native 640x480 canvas on R36S, 24 FPS,
H.264 Baseline/AAC. 16:9 content is fitted to 640x360 with top/bottom bars;
4:3 fills the canvas. No stretching. Borders already in original art remain.
Other screen sizes: --screen-width W --screen-height H (canvas capped at 640x480).
Cache and per-file metadata: game/video-mpv. Old profiles rebuild automatically.
FFmpeg must support libx264/AAC. Original archives and game/video files remain.

Internal Ren'Py fallback only: prepare_videos.cmd or prepare_videos_emergency.cmd.
These are not required when MPV or FFplay is available. Credits still use the internal player.
