<p align="center">
  <img src="assets/ksre.png" width="220" alt="Katawa Shoujo: Re-Engineered">
</p>

# Katawa Shoujo: Re-Engineered — PortMaster

Experimental PortMaster adaptation of **Katawa Shoujo: Re-Engineered** for the R36S and similar Linux handhelds.

This repository contains only the files needed for the port. **The game itself is not included.**

## Current status

### Working / implemented

- PortMaster launcher using the `renpy_8.3.4` runtime.
- R36S controls through GPTOKEYB.
- Offline replacement for Discord Rich Presence (`pypresence`).
- 1920×1080 game layout scaled to a 640×480 physical display instead of opening a Full HD framebuffer.
- Workaround for the `ImageDissolve` / `Expected an image, but got a general displayable` crash seen on the handheld runtime.
- Saves kept inside the port folder.
- Launcher argument bug from 1.0.0 fixed: PortMaster controller arguments are no longer forwarded to `startRENPY` as a game directory.

### Still pending

- Full playthrough testing on real hardware.
- Re-enabling every original transition without triggering the Ren'Py handheld crash.
- Verifying every route, menu, save/load case and suspend/resume.
- Official PortMaster submission/acceptance.

## Installation

1. Install or update PortMaster on the handheld.
2. Copy the contents of `port/` to your `roms/ports/` folder.
3. Copy the contents of the official KSRE `game` folder into:

   `roms/ports/ksre/game/`

4. Keep the included `000_portmaster_early.rpy`, `001_portmaster_display.rpy`, `002_portmaster_compat.rpy` and `portmaster-packages` folder.
5. Launch **Katawa Shoujo Re-Engineered** from Ports.

If it fails, check `roms/ports/ksre/log.txt` and `traceback.txt`.

## Controls

| Button | Action |
|---|---|
| A | Confirm |
| B | Back |
| X | Skip / Ctrl |
| Y | Hide interface |
| D-Pad / Left Stick | Navigate |
| Right Stick | Mouse cursor |
| L1 / R1 | Page Up / Page Down |

## Credits

- **Katawa Shoujo: Re-Engineered:** Fleeting Heartbeat Studios
- **Katawa Shoujo:** Four Leaf Studios
- **PortMaster:** PortsMaster project
- **Port:** Jonathan Maldonado

The KSRE icon shown above comes from the upstream KSRE project and is included unmodified. Game code and assets retain their original licenses.
