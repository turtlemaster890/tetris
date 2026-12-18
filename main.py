from getkey import getkey, keys

from display import show_game
from game import PlayerControlledTetris


def run():
    while True:
        game = PlayerControlledTetris()

        game.run()

        main_display = [
            "Your score:".center(12),
            str(game.points).center(12),
            "R to replay".center(12),
            "Esc to exit".center(12),
        ]
        if game.points > game.high_score:
            sub_display = ["New high".center(12), "Score!".center(12)] + [" " * 12] * 3
        else:
            sub_display = None
        show_game(game.board, top=main_display, bottom=sub_display)
        while True:
            key = getkey()
            if not isinstance(key, str):
                continue
            if key.lower() == "r":
                break
            if key == keys.ESC:
                return


if __name__ == "__main__":
    run()
