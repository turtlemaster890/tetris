import math
from threading import Thread
import time
from display import show_game
from getkey import getkey, keys

pieces = [
    [
        [1, 1, 1],
        [1, 0, 0]
    ],
    [
        [1, 1, 1],
        [0, 0, 1]
    ],
    [
        [1, 1],
        [1, 1]
    ],
    [
        [1, 1, 1, 1]
    ],
    [
        [1, 1, 1],
        [0, 1, 0]
    ]
]

board = [
    ["  "] * 10
    for _ in range(12)
]

def get_central_piece(piece: list[list[int]]) -> tuple[int, int]:
    x = math.ceil(len(piece[0]) / 2) + 1
    y = math.ceil(len(piece) / 2) + 1
    return (x, y)

x, y = 4, 0

current_piece = pieces[0]

current_char = "❈ "

def display():
    while True:
        print("\x1bc")
        display_board = [line.copy() for line in board]
        start_x, start_y = get_central_piece(current_piece)
        start_x += x
        start_y += y
        for y_offset, row in enumerate(current_piece):
            for x_offset, char in enumerate(row):
                print(char, row, start_x + x_offset, start_y + y_offset)
                if char != 0:
                    display_board[start_y + y_offset][start_x + x_offset] = current_char

        show_game(board)
        time.sleep(0.2)

def can_move_down():
    start_x, start_y = x - get_central_piece(current_piece)[0], y - get_central_piece(current_piece)[1]
    for offset_y in range(len(current_piece)):
        for offset_x in range(len(current_piece[0])):
            if start_y + offset_y + 1 < len(board) and board[start_y + offset_y + 1][start_x + offset_x] != "  ":
                return False
    return True
    
def input_loop():
    global x, y
    while True:
        key = getkey()
        match key:
            case keys.LEFT:
                if x > get_central_piece(current_piece)[0]:
                    x -= 1

            case keys.RIGHT:
                if x < len(board) + get_central_piece(current_piece)[0] - len(current_piece[0]) - 1:
                    x += 1

            case keys.DOWN:
                if can_move_down():
                    y += 1


display_thread = Thread(target=display, daemon=True)
display_thread.run()
input_loop()