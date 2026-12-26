# KSRE 2.0.1 uses a 1920x1080 layout. These sizes give roughly 14, 16 and
# 18 pixels in the R36S's 640x360 game view.
default persistent.pm_dialogue_size = 42

# Short labels for the space alongside the font choices. KSRE already
# translates "Default" in its Accessibility menu.
define _pm_dialogue_labels = {
    None: ("Dialogue size", "Large", "Extra large"),
    "de": ("Textgröße", "Groß", "Sehr groß"),
    "es": ("Tamaño", "Grande", "Muy grande"),
    "fr": ("Taille du texte", "Grand", "Très grand"),
    "ru": ("Размер текста", "Крупный", "Очень крупный"),
    "zh_hans": ("字号", "大", "特大"),
}

init python:
    import re as _pm_re

    # Long, unbroken exclamations can exceed the whole box in the wider
    # accessibility fonts. Allow character wrapping just for these lines.
    _pm_long_word = _pm_re.compile(r"[A-Za-zÀ-žА-яЁё]{40,}")

    config.variants.insert(0, "pm_ksre")
    # Game menus suppress normal overlays. Leave KSRE's menu and its actions
    # intact and draw the controls only while Accessibility is open.
    config.always_shown_screens.append("_pm_dialogue_settings")

init 100 python:
    # The engine's DejaVu transform discards the Chinese font group. Keep
    # KSRE's fallback for CJK, building the combined map only when needed.
    from functools import lru_cache as _pm_lru_cache
    _pm_dejavu = config.font_transforms["dejavusans"]

    @_pm_lru_cache(maxsize=1)
    def _pm_chinese_dejavu(font):
        return FontGroup().add(_pm_dejavu(font), 0, 0x2e7f).add(font, None, None)

    def _pm_dialogue_dejavu(font):
        if preferences.language == "zh_hans" and isinstance(font, FontGroup):
            return _pm_chinese_dejavu(font)
        return _pm_dejavu(font)

    config.font_transforms["dejavusans"] = _pm_dialogue_dejavu

screen _pm_dialogue_settings():
    zorder 1

    if renpy.get_screen("accessibility"):
        $ heading, large, extra = _pm_dialogue_labels.get(preferences.language, _pm_dialogue_labels[None])
        vbox:
            # The Chinese menu is narrower, bringing its font choices closer.
            xpos (1050 if preferences.language == "zh_hans" else 1008)
            ypos 245
            at colorblind(persistent.colorblind)

            text heading style "gui_text" bold True size bold_size
            for points, caption in ((42, _("Default")), (48, large), (54, extra)):
                textbutton caption:
                    id ("size_%d" % points)
                    style "check_button"
                    text_style "check_button_text"
                    action [SetField(persistent, "pm_dialogue_size", points), Function(renpy.save_persistent)]

# Use the stock character widget IDs so typewriter text, name colors and
# rollback keep working. Only the regular dialogue screen uses this variant.
screen say(who, what):
    variant "pm_ksre"
    style_prefix "say"

    # Keep the lower edge fixed. The nameplate overlaps the top of the box
    # by 81 virtual pixels in KSRE, leaving 64 pixels for the speaker's name.
    vbox:
        xfill True
        ypos 0.99
        yanchor 1.0
        spacing -81

        if who and who.strip():
            window:
                id "namebox"
                style_suffix "namebox"
                at colorblind(persistent.colorblind)
                ypos 0
                text who id "who"

        window:
            id "window"
            ypos 0
            yanchor 0
            yminimum 199
            ymaximum None
            yfill False
            bottom_padding 10
            text what:
                id "what"
                size persistent.pm_dialogue_size
                if _pm_long_word.search(what):
                    language "anywhere"
