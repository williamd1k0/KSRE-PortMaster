# Desktop only. Run twice with the same disposable KSRE saves (see README).
init 1200 python:
    config.gl2 = False

    def _pm_probe_dialogue(*args, **kwargs):
        import os
        renpy.display.interface.start()
        expected = int(os.environ.get("PM_EXPECT_DIALOGUE_SIZE", "42"))
        assert persistent.pm_dialogue_size == expected, persistent.pm_dialogue_size
        preferences.text_cps = 0

        panel = "_pm_dialogue_settings"
        renpy.show_screen("accessibility")
        renpy.pause(.1, hard=True)
        renpy.set_focus(panel, "size_42")
        renpy.pause(.1, hard=True)

        def press(event):
            renpy.queue_event(event)
            renpy.pause(.1, hard=True)

        # Cross from the size column to Fonts and back with the D-pad.
        press("focus_left")
        assert renpy.display.focus.focus_coordinates()[0] < 960
        press("focus_right")
        for size in (42, 48, 54):
            if size != 42:
                press("focus_down")
            assert renpy.display.focus.focus_coordinates()[0] >= 960
            press("button_select")
            assert persistent.pm_dialogue_size == size

        renpy.hide_screen("accessibility")
        renpy.pause(.1, hard=True)
        assert renpy.get_widget(panel, "size_42") is None

        for font in ("none", "dejavusans", "opendyslexic"):
            renpy.run(Preference("font transform", font))
            for speaker, line in ((hi, "Short."), (narrator, "A longer sentence for wrapping. " * 10),
                                  (hi, "A" * 60)):
                renpy.say(speaker, line, interact=False)
                box = renpy.get_widget("say", "window")
                text = renpy.get_widget("say", "what")
                assert text.style.size == 54
                assert (renpy.get_widget("say", "who") is None) == (speaker is narrator)
                renpy.pause(.1, hard=True)
                width, height = text.size(1648)
                assert width <= 1648 and height + 20 <= box.window_size[1]
                assert (box.window_size[1] > 199) == (speaker is narrator)

        renpy.run(Preference("font transform", "none"))
        print("DIALOGUE_PROBE passed starting_size=%d saved_size=54" % expected)
        renpy.quit()

    renpy.movie_cutscene = _pm_probe_dialogue
