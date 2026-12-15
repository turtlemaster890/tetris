import math
import random
import time
from threading import Thread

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


pos = [4, 0]

current_piece = pieces[0]

current_char = "❈ "


def display():
    while True:
        print("\x1bc")
        display_board = [line.copy() for line in board]
        start_x, start_y = (
            pos[0] - get_central_piece(current_piece)[0],
            pos[1] - get_central_piece(current_piece)[1],
        )
        for y_offset, row in enumerate(current_piece):
            for x_offset, char in enumerate(row):
                # print(start_x + x_offset, x, get_central_piece(current_piece))
                if char != 0:
                    display_board[start_y + y_offset][start_x + x_offset] = current_char

        show_game(display_board)
        time.sleep(0.2)


def can_move_down():
    start_x, start_y = (
        pos[0] - get_central_piece(current_piece)[0],
        pos[1] - get_central_piece(current_piece)[1],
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


def move_down():
    global current_piece, current_char, pos
    if not can_move_down():
        start_x, start_y = (
            pos[0] - get_central_piece(current_piece)[0],
            pos[1] - get_central_piece(current_piece)[1]
        )
        for y_offset, row in enumerate(current_piece):
            for x_offset, char in enumerate(row):
                if char != 0:
                    board[start_y + y_offset][start_x + x_offset] = current_char

        current_piece = random.choice(pieces)
        current_char = random.choice("❈❉❊✲✼✱✽❋❃") + " "
        pos = [4, 0]
    else:
        pos[1] += 1


def input_loop():
    while True:
        key = getkey()
        match key:
            case keys.LEFT:
                if pos[0] > get_central_piece(current_piece)[0]:
                    pos[0] -= 1

            case keys.RIGHT:
                if (
                    pos[0]
                    < len(board[0])
                    + get_central_piece(current_piece)[0]
                    - len(current_piece[0])
                ):
                    pos[0] += 1

            case keys.DOWN:
                move_down()


display_thread = Thread(target=display, daemon=True)
display_thread.start()
input_thread = Thread(target=input_loop, daemon=True)
input_thread.run()