# Compatibility workaround for ImageDissolve crashes seen with the handheld runtime.
# Original transitions can be restored later once each one is verified on hardware.
init 999 python:
    def _pm_no_transition(transition, paired):
        return None

    def _pm_set_config(name, value):
        try:
            getattr(config, name)
            setattr(config, name, value)
        except Exception:
            pass

    _pm_set_config("with_callback", _pm_no_transition)

    for _pm_name in (
        "adv_nvl_transition",
        "after_load_transition",
        "end_game_transition",
        "end_splash_transition",
        "enter_replay_transition",
        "enter_transition",
        "enter_yesno_transition",
        "exit_replay_transition",
        "exit_transition",
        "exit_yesno_transition",
        "game_main_transition",
        "intra_transition",
        "main_game_transition",
        "nvl_adv_transition",
        "say_attribute_transition",
        "window_hide_transition",
        "window_show_transition",
    ):
        _pm_set_config(_pm_name, None)

    _pm_set_config("pause_with_transition", False)

    try:
        preferences.transitions = 0
    except Exception:
        pass

    try:
        renpy.store._scene_show_hide_transition = None
    except Exception:
        pass
