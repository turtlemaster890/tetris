import json
import math
import random
import time
from threading import Event, Thread
from typing import Any

from getkey import getkey, keys

from display import show_game

pieces = [
    [[1, 1, 1], [1, 0, 0], [0, 0, 0]],
    [[1, 1, 1], [0, 0, 1], [0, 0, 0]],
    [[0, 0, 0, 0], [0, 1, 1, 0], [0, 1, 1, 0], [0, 0, 0, 0]],
    [[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]],
    [[0, 1, 0], [1, 1, 1], [0, 0, 0]],
    [[1, 1, 0], [0, 1, 1], [0, 0, 0]],
    [[0, 1, 1], [1, 1, 0], [0, 0, 0]],
]

kicks: dict[int, dict[int, list[tuple[int, int]]]] = {
    3: {
        1: [(0, 0), (-1, 0), (-1, -1), (0, +2), (-1, +2)],
        2: [(0, 0), (+1, 0), (+1, +1), (0, -2), (+1, -2)],
        3: [(0, 0), (+1, 0), (+1, -1), (0, +2), (+1, +2)],
        0: [(0, 0), (-1, 0), (-1, +1), (0, -2), (-1, -2)],
    },
    4: {
        1: [(0, 0), (-2, 0), (+1, 0), (-2, +1), (+1, -2)],
        2: [(0, 0), (-1, 0), (+2, 0), (-1, -2), (+2, +1)],
        3: [(0, 0), (+2, 0), (-1, 0), (+2, -1), (-1, +2)],
        0: [(0, 0), (+1, 0), (-2, 0), (+1, +2), (-2, -1)],
    },
}


def get_central_piece(piece: list[list[int]]) -> tuple[int, int]:
    # horiz_bias = current_rotation % 3 > 0
    # vert_bias = current_rotation > 1
    x = math.ceil(len(piece[0]) / 2) - 1
    # if current_rotation % 3 > 0:
    #     x = len(piece[0]) - x - 1
    y = math.ceil(len(piece) / 2) - 1
    # if current_rotation > 1:
    #     y = len(piece) - y - 1
    return (x, y)


board = [["  "] * 10 for _ in range(12)]

x, y = 4, 0

current_rotation = 0

points = 0

high_score = 0

piece_bag = pieces.copy()

random.shuffle(piece_bag)

def get_piece() -> list[list[int]]:
    global piece_bag
    if len(piece_bag) == 0:
        piece_bag = pieces.copy()
        random.shuffle(piece_bag)
    return piece_bag.pop()

current_piece = get_piece()

current_char = (
    f"\x1b[9{random.randint(0, 7)}m" + random.choice("❈❉❊✲✼✱✽❋❃") + " \x1b[0m"
)

next_piece = get_piece()
next_char = f"\x1b[9{random.randint(0, 7)}m" + random.choice("❈❉❊✲✼✱✽❋❃") + " \x1b[0m"

redraw_event = Event()

playing_event = Event()
playing_event.set()

game_over_event = Event()

leniency_frame = True


def display():
    while True:
        if game_over_event.is_set():
            break
        print("\x1bc")
        # print(current_rotation, x, y)
        # print(playing_event.is_set())
        display_board = [line.copy() for line in board]
        start_x, start_y = (
            x - get_central_piece(current_piece)[0],
            y - get_central_piece(current_piece)[1],
        )
        for y_offset, row in enumerate(current_piece):
            for x_offset, char in enumerate(row):
                # print(start_x + x_offset, x, get_central_piece(current_piece))
                if char != 0 and start_y + y_offset >= 0:
                    display_board[start_y + y_offset][start_x + x_offset] = current_char

        ghost_y = y
        while can_place_piece(x, ghost_y + 1):
            ghost_y += 1

        if ghost_y != y:
            start_x, start_y = (
                x - get_central_piece(current_piece)[0],
                ghost_y - get_central_piece(current_piece)[1],
            )
            for y_offset, row in enumerate(current_piece):
                for x_offset, char in enumerate(row):
                    if (
                        char != 0
                        and start_y + y_offset >= 0
                        and display_board[start_y + y_offset][start_x + x_offset]
                        == "  "
                    ):
                        display_board[start_y + y_offset][start_x + x_offset] = (
                            "\x1b[2m" + current_char
                        )

        # score_text = f"SCORE: {points:5d}"
        box_text = [
            "SCORE:      ",
            f"{points:5d}".ljust(12),
            "HIGH SCORE: ",
            f"{high_score:5d}".ljust(12),
        ] + [" " * 12]

        next_piece_text: list[str] = []
        x_offset = get_central_piece(next_piece)[0]
        for row in next_piece:
            next_piece_text.append(
                "".join(
                    next_char if c != 0 else "  "
                    for c in [0] * math.ceil((6 - len(row)) / 2)
                    + row
                    + [0] * ((6 - len(row)) // 2)
                )
            )
        for _ in range(5 - len(next_piece_text)):
            next_piece_text.append(" " * 12)

        show_game(display_board, top=next_piece_text, bottom=box_text)
        # time.sleep(0.2)
        redraw_event.wait()
        redraw_event.clear()


def can_place_piece(x: int, y: int, piece: list[list[int]] | None = None) -> bool:
    if piece is None:
        piece = current_piece
    start_x, start_y = (
        x - get_central_piece(piece)[0],
        y - get_central_piece(piece)[1],
    )
    for offset_y, row in enumerate(piece):
        for offset_x, char in enumerate(row):
            if char != 0:
                if start_y + offset_y >= len(board):
                    return False
                #     return False
                if start_x + offset_x < 0:
                    return False
                if start_x + offset_x >= len(board[0]):
                    return False
                if start_y + offset_y < 0:
                    continue
                if board[start_y + offset_y][start_x + offset_x] != "  ":
                    return False

    return True


def can_move_down() -> bool:
    start_x, start_y = (
        x - get_central_piece(current_piece)[0],
        y - get_central_piece(current_piece)[1],
    )
    for offset_y, row in enumerate(current_piece):
        for offset_x, char in enumerate(row):
            if char != 0:
                if (
                    start_y + offset_y + 1 < len(board)
                    and board[start_y + offset_y + 1][start_x + offset_x] != "  "
                ):
                    return False
                if start_y + offset_y + 1 >= len(board):
                    return False
    return True


def clean_rows():
    global board, points
    row = len(board)
    cleared_rows: list[int] = []
    playing_event.clear()
    while True:
        row -= 1
        if row < 0:
            break
        if all(char != "  " for char in board[row]):
            board[row][0] = "━─"
            redraw_event.set()
            for i in range(1, len(board[row])):
                time.sleep(0.1)
                board[row][i - 1] = "  "
                board[row][i] = "━─"
                redraw_event.set()
            time.sleep(0.1)
            board[row][-1] = "  "
            redraw_event.set()
            # time.sleep(0.1)
            # del board[row]
            # board.insert(0, ["  "] * len(board[0]))
            points += int(2500 * (1 + len(cleared_rows) * 0.25))
            cleared_rows.append(row)
            row = len(board)
            continue
    board = [row for i, row in enumerate(board) if i not in cleared_rows]
    for _ in range(len(cleared_rows)):
        board.insert(0, ["  "] * len(board[0]))
    playing_event.set()


def move_down():
    global \
        current_piece, \
        current_char, \
        x, \
        y, \
        points, \
        leniency_frame, \
        next_piece, \
        next_char, \
        current_rotation
    # if not can_move_down():
    if not can_place_piece(x, y + 1):
        if leniency_frame:
            leniency_frame = False
        else:
            if not can_place_piece(x, y):
                game_over_event.set()
            leniency_frame = True
            start_x, start_y = (
                x - get_central_piece(current_piece)[0],
                y - get_central_piece(current_piece)[1],
            )
            for y_offset, row in enumerate(current_piece):
                for x_offset, char in enumerate(row):
                    if char != 0:
                        if start_y + y_offset < 0:
                            game_over_event.set()
                        board[start_y + y_offset][start_x + x_offset] = current_char

            points += 100

            redraw_event.set()

            # current_piece = random.choice(pieces)
            # current_char = (
            #     f"\x1b[0;9{random.randint(0, 7)}m"
            #     + random.choice("❈❉❊✲✼✱✽❋❃")
            #     + " \x1b[0m"
            # )
            current_piece = next_piece
            next_piece = get_piece()
            current_char = next_char
            next_char = (
                f"\x1b[9{random.randint(0, 7)}m"
                + random.choice("❈❉❊✲✼✱✽❋❃")
                + " \x1b[0m"
            )
            x, y = 4, 0
            current_rotation = 0

            if not can_place_piece(x, y):
                game_over_event.set()

            clean_rows()
    else:
        leniency_frame = True
        y += 1
    redraw_event.set()


def can_move_side(side: int) -> bool:
    start_x, start_y = (
        x - get_central_piece(current_piece)[0],
        y - get_central_piece(current_piece)[1],
    )
    for offset_y, row in enumerate(current_piece):
        for offset_x, char in enumerate(row):
            if char != 0:
                if (
                    0 <= start_x + offset_x + side < len(board[0])
                    and board[start_y + offset_y][start_x + offset_x + side] != "  "
                ):
                    return False
                if start_x + offset_x + side < 0 or start_x + offset_x + side >= len(
                    board[0]
                ):
                    return False
    return True


def move_side(side: int):
    global x
    # if can_move_side(side):
    if can_place_piece(x + side, y):
        x += side
    redraw_event.set()


def rotate():
    global current_rotation, current_piece, x, y
    new_piece = [[0] * len(current_piece) for _ in range(len(current_piece[0]))]
    for i, row in enumerate(current_piece):
        for j, char in enumerate(row):
            new_piece[j][-1 - i] = char

    current_rotation += 1
    current_rotation %= 4

    # if can_place_piece(x, y, new_piece):
    #     current_piece = new_piece
    #     redraw_event.set()

    for x_offset, y_offset in kicks[len(current_piece)][current_rotation]:
        if can_place_piece(x + x_offset, y + y_offset, new_piece):
            x += x_offset
            y += y_offset
            current_piece = new_piece
            redraw_event.set()
            break
    else:
        current_rotation -= 1
        current_rotation %= 4


def input_loop():
    global points, leniency_frame
    while True:
        if game_over_event.is_set():
            break
        key = getkey()
        if not playing_event.is_set():
            continue
        match key:
            case keys.LEFT:
                move_side(-1)

            case keys.RIGHT:
                move_side(1)

            case keys.DOWN:
                leniency_frame = False
                move_down()

            case keys.UP:
                rotate()

            case keys.SPACE:
                while can_place_piece(x, y + 1):
                    move_down()
                points += 100
                leniency_frame = False
                move_down()
        while getkey(blocking=False):
            pass


def grav_loop():
    while True:
        if game_over_event.is_set():
            redraw_event.set()
            break
        move_down()
        time.sleep(0.35)
        playing_event.wait()


def run():
    global \
        high_score, \
        x, \
        y, \
        current_rotation, \
        points, \
        current_piece, \
        current_char, \
        next_piece, \
        next_char, \
        board, \
        piece_bag
    while True:
        board = [["  "] * 10 for _ in range(12)]

        x, y = 4, 0

        current_rotation = 0

        points = 0

        piece_bag = pieces.copy()

        random.shuffle(piece_bag)

        current_piece = get_piece()

        current_char = (
            f"\x1b[9{random.randint(0, 7)}m" + random.choice("❈❉❊✲✼✱✽❋❃") + " \x1b[0m"
        )

        next_piece = get_piece()
        next_char = (
            f"\x1b[9{random.randint(0, 7)}m" + random.choice("❈❉❊✲✼✱✽❋❃") + " \x1b[0m"
        )

        try:
            with open("tetris_stats.json", "r") as f:
                data: dict[str, Any] = json.load(f)
                high_score = data["high_score"]
        except FileNotFoundError:
            high_score = 0
        game_over_event.clear()
        display_thread = Thread(target=display, daemon=True)
        display_thread.start()
        grav_thread = Thread(target=grav_loop, daemon=True)
        grav_thread.start()
        input_thread = Thread(target=input_loop, daemon=True)
        input_thread.start()

        while not game_over_event.is_set():
            time.sleep(0.1)

        main_display = [
            "Your score:".center(12),
            str(points).center(12),
            "R to replay".center(12),
            "Esc to exit".center(12),
        ]
        if points > high_score:
            sub_display = ["New high".center(12), "Score!".center(12)] + [" " * 12] * 3
            try:
                with open("tetris_stats.json", "r") as f:
                    data = json.load(f)
            except FileNotFoundError:
                data = {}
            data["high_score"] = points
            with open("tetris_stats.json", "w") as f:
                json.dump(data, f, indent=4)
        else:
            sub_display = None
        show_game(board, top=main_display, bottom=sub_display)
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
