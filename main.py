from getkey import getkey, keys

from display import show_game
from game import PlayerControlledTetris


def run():
    settings = {
        "charList": [
            ["Stars", "Blocks"],
            [[(c + " ") for c in "❈❉❊✲✼✱✽❋❃"], ["██"]],
            0,
        ],
        "blinking": [["Blink", "No Blink"], ["\x1b[5m", ""], 1],
        "hasGhost": [["Ghost", "No Ghost"], [True, False], 0],
        "colour": [["Colourful", "Not"], [7, 0], 0],
    }

    def get_setting(key: str):
        s = settings[key]
        return s[1][s[2]]

    while True:
        blink_char = get_setting("blinking")
        game = PlayerControlledTetris(
            [blink_char + c for c in get_setting("charList")],
            get_setting("hasGhost"),
            get_setting("colour"),
        )

        game.run()

        main_display = [
            "Your score:".center(12),
            str(game.points).center(12),
            "R to replay".center(12),
            "Esc to exit".center(12),
        ]
        if game.points > game.high_score:
            sub_display = [
                "New high".center(12),
                "Score!".center(12),
                "S for".center(12),
                "Settings!".center(12),
                " " * 12,
            ]
        else:
            sub_display = ["S for".center(12), "Settings!".center(12)] + [" " * 12] * 3
        while True:
            print("\x1bc")
            show_game(game.board, top=main_display, bottom=sub_display)
            key = getkey()
            if not isinstance(key, str):
                continue
            if key.lower() == "r":
                break
            if key == keys.ESC:
                return
            if key.lower() == "s":
                current_option = 0
                while True:
                    print("\x1bc")
                    settings_display = []
                    for i, setting in enumerate(settings.values()):
                        options = setting[0]
                        current = setting[2]
                        current_output = ""
                        n_options = len(options)
                        center_space = 20 // n_options
                        for j, option in enumerate(options):
                            if i == current_option and j == current:
                                current_output += (
                                    "\x1b[0;95m"
                                    + option.center(center_space)
                                    + "\x1b[0m"
                                )
                            else:
                                current_output += option.center(center_space)
                        settings_display.append([current_output])

                    settings_display.extend([[" " * 20]] * (12 - len(settings_display)))

                    controls = [
                        "Arrows to".center(12),
                        "Navigate".center(12),
                        "Esc to".center(12),
                        "Go back".center(12),
                    ]
                    show_game(settings_display, top=controls)
                    key = getkey()
                    if key == keys.ESC:
                        break
                    if key == keys.LEFT:
                        setting = settings[list(settings.keys())[current_option]]
                        setting[2] -= 1
                        setting[2] %= len(setting[1])
                    if key == keys.RIGHT:
                        setting = settings[list(settings.keys())[current_option]]
                        setting[2] += 1
                        setting[2] %= len(setting[1])
                    if key == keys.UP:
                        current_option -= 1
                        current_option %= len(settings)
                    if key == keys.DOWN:
                        current_option += 1
                        current_option %= len(settings)


if __name__ == "__main__":
    run()
