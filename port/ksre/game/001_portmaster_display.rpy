# Keep KSRE's 1920x1080 layout, but render to the R36S framebuffer.
init -500 python:
    import os

    try:
        config.physical_width = int(os.environ.get("PM_SCREEN_WIDTH", "640"))
        config.physical_height = int(os.environ.get("PM_SCREEN_HEIGHT", "480"))
    except Exception:
        config.physical_width = 640
        config.physical_height = 480

    try:
        preferences.fullscreen = True
    except Exception:
        pass

# The handheld scales the SDL output to the entire panel. Fit the game
# in panel coordinates even if SDL reports a different window aspect.
init 1000 python:
    def _pm_view_size(width, height):
        panel_w, panel_h = config.physical_width, config.physical_height
        game_w, game_h = config.screen_width, config.screen_height
        ratio = (game_w * panel_h) / float(game_h * panel_w)
        return (max(1, round(width * min(1, ratio))),
                max(1, round(height * min(1, 1 / ratio))))

    def _pm_gl_view(width, height):
        view = _pm_view_size(width, height)
        print("[KSRE PortMaster] GL window %dx%d, view %dx%d" %
              (width, height, view[0], view[1]))
        return view

    def _pm_log_renderer():
        if renpy.display.draw is not None and not getattr(_pm_log_renderer, "logged", False):
            print("[KSRE PortMaster] Renderer: %s" % renpy.get_renderer_info().get("renderer"))
            _pm_log_renderer.logged = True

    config.interact_callbacks.append(_pm_log_renderer)

    if os.environ.get("PM_KEEP_ASPECT", "1") != "0":
        config.adjust_view_size = _pm_gl_view

        # SWDraw ignores adjust_view_size. Keep its full-size render buffer
        # and scale directly into a centered region of the SDL surface.
        import renpy.display.swdraw as _pm_sw

        class _PMPanelDraw(_pm_sw.SWDraw):
            _pm_offset = (0, 0)

            def init(self, virtual_size):
                result = super().init(virtual_size)
                width, height = config.physical_width, config.physical_height
                vw, vh = _pm_view_size(width, height)
                if (vw, vh) == (width, height) or self.window is self.screen:
                    return result

                panel = _pm_sw.pygame.display.set_mode((width, height), 0, 32)
                width, height = panel.get_size()
                vw, vh = _pm_view_size(width, height)
                x, y = (width - vw) // 2, (height - vh) // 2
                panel.fill((0, 0, 0))
                self.screen = panel.subsurface((x, y, vw, vh))
                self.fullscreen_surface = self.screen
                self.scale_factor = vw / float(virtual_size[0])
                self._pm_offset = (x, y)
                print("[KSRE PortMaster] SW panel %dx%d, view %dx%d at %d,%d" %
                      (width, height, vw, vh, x, y))
                return result

            def translate_point(self, x, y):
                return super().translate_point(x - self._pm_offset[0], y - self._pm_offset[1])

            def untranslate_point(self, x, y):
                px, py = super().untranslate_point(x, y)
                return px + self._pm_offset[0], py + self._pm_offset[1]

            def mouse_event(self, ev):
                return self.translate_point(*getattr(ev, "pos", _pm_sw.pygame.mouse.get_pos()))

            def get_mouse_pos(self):
                return self.translate_point(*_pm_sw.pygame.mouse.get_pos())

            def set_mouse_pos(self, x, y):
                return _pm_sw.pygame.mouse.set_pos(self.untranslate_point(x, y))

        _pm_sw.SWDraw = _PMPanelDraw
