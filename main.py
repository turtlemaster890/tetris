import math
import random
import time
from threading import Event, Thread

from getkey import getkey, keys

from display import show_game

pieces = [
    [[1, 1, 1], [1, 0, 0]],
    [[1, 1, 1], [0, 0, 1]],
    [[1, 1], [1, 1]],
    [[1, 1, 1, 1]],
    [[1, 1, 1], [0, 1, 0]],
]

board = [["  "] * 10 for _ in range(12)]


def get_central_piece(piece: list[list[int]]) -> tuple[int, int]:
    x = math.ceil(len(piece[0]) / 2) - 1
    y = math.ceil(len(piece) / 2) - 1
    return (x, y)


x, y = 4, 0

current_piece = pieces[0]

current_char = "❈ "

redraw_event = Event()

def display(redraw_event: Event):
    while True:
        print("\x1bc")
        display_board = [line.copy() for line in board]
        start_x, start_y = (
            x - get_central_piece(current_piece)[0],
            y - get_central_piece(current_piece)[1],
        )
        for y_offset, row in enumerate(current_piece):
            for x_offset, char in enumerate(row):
                # print(start_x + x_offset, x, get_central_piece(current_piece))
                if char != 0:
                    display_board[start_y + y_offset][start_x + x_offset] = current_char

        show_game(display_board)
        # time.sleep(0.2)
        redraw_event.wait()
        redraw_event.clear()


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
    row = len(board)
    cleared_rows: list[int] = []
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
            cleared_rows.append(row)
            row = len(board)
            continue
    for row in cleared_rows:
        del board[row]
        board.insert(0, ["  "] * len(board[0]))


def move_down():
    global current_piece, current_char, x, y
    if not can_move_down():
        start_x, start_y = (
            x - get_central_piece(current_piece)[0],
            y - get_central_piece(current_piece)[1]
        )
        for y_offset, row in enumerate(current_piece):
            for x_offset, char in enumerate(row):
                if char != 0:
                    board[start_y + y_offset][start_x + x_offset] = current_char

        redraw_event.set()

        current_piece = random.choice(pieces)
        current_char = random.choice("❈❉❊✲✼✱✽❋❃") + " "
        x, y = 4, 0
        
        clean_rows()
    else:
        y += 1
    redraw_event.set()


def can_move_side(side: int) -> bool:
    start_x, start_y = (
        x - get_central_piece(current_piece)[0],
        y - get_central_piece(current_piece)[1]
    )
    for offset_y, row in enumerate(current_piece):
        for offset_x, char in enumerate(row):
            if char != 0:
                if 0 <= start_x + offset_x + side < len(board[0]) and board[start_y + offset_y][start_x + offset_x + side] != "  ":
                    return False
                if start_x + offset_x + side < 0 or start_x + offset_x + side >= len(board[0]):
                    return False
    return True
                

def move_side(side: int):
    global x
    if can_move_side(side):
        x += side
    redraw_event.set()

def input_loop():
    while True:
        key = getkey()
        match key:
            case keys.LEFT:
                move_side(-1)

            case keys.RIGHT:
                move_side(1)

            case keys.DOWN:
                move_down()


display_thread = Thread(target=display, daemon=True, args=[redraw_event])
display_thread.start()
input_thread = Thread(target=input_loop, daemon=True)
input_thread.run()