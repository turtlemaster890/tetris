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
    x = math.ceil(len(piece[0]) / 2) - 1
    y = math.ceil(len(piece) / 2) - 1
    return (x, y)


class TetrisGame:
    def __init__(self):
        self.char_list = [(c + " ") for c in "❈❉❊✲✼✱✽❋❃"]
        self.max_colour = 7
        self.reset()

    def reset(self):
        self.board = [["  "] * 10 for _ in range(12)]

        self.x, self.y = 4, 0

        self.current_rotation = 0

        self.points = 0

        self.high_score = 0

        try:
            with open("tetris_stats.json", "r") as f:
                data: dict[str, Any] = json.load(f)
                self.high_score = data["high_score"]
        except FileNotFoundError:
            self.high_score = 0

        self.piece_bag = pieces.copy()

        random.shuffle(self.piece_bag)

        self.current_piece = self.get_piece()

        self.current_char = (
            f"\x1b[9{random.randint(0, self.max_colour)}m"
            + random.choice(self.char_list)
            + "\x1b[0m"
        )

        self.next_piece = self.get_piece()
        self.next_char = (
            f"\x1b[9{random.randint(0, self.max_colour)}m"
            + random.choice(self.char_list)
            + "\x1b[0m"
        )

        self.redraw_event = Event()

        self.playing_event = Event()
        self.playing_event.set()

        self.game_over_event = Event()

        self.leniency_frame = True

    def get_piece(self) -> list[list[int]]:
        if len(self.piece_bag) == 0:
            self.piece_bag = pieces.copy()
            random.shuffle(self.piece_bag)
        return self.piece_bag.pop()

    def can_place_piece(
        self, x: int, y: int, piece: list[list[int]] | None = None
    ) -> bool:
        if piece is None:
            piece = self.current_piece
        start_x, start_y = (
            x - get_central_piece(piece)[0],
            y - get_central_piece(piece)[1],
        )
        for offset_y, row in enumerate(piece):
            for offset_x, char in enumerate(row):
                if char != 0:
                    if start_y + offset_y >= len(self.board):
                        return False
                    #     return False
                    if start_x + offset_x < 0:
                        return False
                    if start_x + offset_x >= len(self.board[0]):
                        return False
                    if start_y + offset_y < 0:
                        continue
                    if self.board[start_y + offset_y][start_x + offset_x] != "  ":
                        return False

        return True

    def can_move_down(self) -> bool:
        start_x, start_y = (
            self.x - get_central_piece(self.current_piece)[0],
            self.y - get_central_piece(self.current_piece)[1],
        )
        for offset_y, row in enumerate(self.current_piece):
            for offset_x, char in enumerate(row):
                if char != 0:
                    if (
                        start_y + offset_y + 1 < len(self.board)
                        and self.board[start_y + offset_y + 1][start_x + offset_x]
                        != "  "
                    ):
                        return False
                    if start_y + offset_y + 1 >= len(self.board):
                        return False
        return True

    def clean_rows(self):
        row = len(self.board)
        cleared_rows: list[int] = []
        self.playing_event.clear()
        while True:
            row -= 1
            if row < 0:
                break
            if all(char != "  " for char in self.board[row]):
                self.board[row][0] = "━─"
                self.redraw_event.set()
                for i in range(1, len(self.board[row])):
                    time.sleep(0.05)
                    self.board[row][i - 1] = "  "
                    self.board[row][i] = "━─"
                    self.redraw_event.set()
                time.sleep(0.05)
                self.board[row][-1] = "  "
                self.redraw_event.set()
                self.points += int(2500 * (1 + len(cleared_rows) * 0.25))
                cleared_rows.append(row)
                row = len(self.board)
                continue
        self.board = [row for i, row in enumerate(self.board) if i not in cleared_rows]
        for _ in range(len(cleared_rows)):
            self.board.insert(0, ["  "] * len(self.board[0]))
        self.playing_event.set()

    def move_down(self):
        if not self.can_place_piece(self.x, self.y + 1):
            if self.leniency_frame:
                self.leniency_frame = False
            else:
                if not self.can_place_piece(self.x, self.y):
                    self.game_over_event.set()
                self.leniency_frame = True
                start_x, start_y = (
                    self.x - get_central_piece(self.current_piece)[0],
                    self.y - get_central_piece(self.current_piece)[1],
                )
                for y_offset, row in enumerate(self.current_piece):
                    for x_offset, char in enumerate(row):
                        if char != 0:
                            if start_y + y_offset < 0:
                                self.game_over_event.set()
                            self.board[start_y + y_offset][start_x + x_offset] = (
                                self.current_char
                            )

                self.points += 100

                self.redraw_event.set()

                self.current_piece = self.next_piece
                self.next_piece = self.get_piece()
                self.current_char = self.next_char
                self.next_char = (
                    f"\x1b[9{random.randint(0, self.max_colour)}m"
                    + random.choice(self.char_list)
                    + "\x1b[0m"
                )
                self.x, self.y = 4, 0
                self.current_rotation = 0

                if not self.can_place_piece(self.x, self.y):
                    self.game_over_event.set()

                self.clean_rows()
        else:
            self.leniency_frame = True
            self.y += 1
        self.redraw_event.set()

    def can_move_side(self, side: int) -> bool:
        start_x, start_y = (
            self.x - get_central_piece(self.current_piece)[0],
            self.y - get_central_piece(self.current_piece)[1],
        )
        for offset_y, row in enumerate(self.current_piece):
            for offset_x, char in enumerate(row):
                if char != 0:
                    if (
                        0 <= start_x + offset_x + side < len(self.board[0])
                        and self.board[start_y + offset_y][start_x + offset_x + side]
                        != "  "
                    ):
                        return False
                    if (
                        start_x + offset_x + side < 0
                        or start_x + offset_x + side >= len(self.board[0])
                    ):
                        return False
        return True

    def move_side(self, side: int):
        if self.can_place_piece(self.x + side, self.y):
            self.x += side
        self.redraw_event.set()

    def rotate(self):
        new_piece = [
            [0] * len(self.current_piece) for _ in range(len(self.current_piece[0]))
        ]
        for i, row in enumerate(self.current_piece):
            for j, char in enumerate(row):
                new_piece[j][-1 - i] = char

        self.current_rotation += 1
        self.current_rotation %= 4

        for x_offset, y_offset in kicks[len(self.current_piece)][self.current_rotation]:
            if self.can_place_piece(self.x + x_offset, self.y + y_offset, new_piece):
                self.x += x_offset
                self.y += y_offset
                self.current_piece = new_piece
                self.redraw_event.set()
                break
        else:
            self.current_rotation -= 1
            self.current_rotation %= 4


class PlayerControlledTetris(TetrisGame):
    def __init__(
        self,
        charList: str | list = "❈❉❊✲✼✱✽❋❃",
        hasGhost: bool = True,
        maxColour: int = 7,
    ):
        # super().__init__()
        self.char_list = charList
        self.has_ghost = hasGhost
        self.max_colour = maxColour
        self.reset()

    def display(self):
        while True:
            if self.game_over_event.is_set():
                break
            print("\x1bc")
            display_board = [line.copy() for line in self.board]
            start_x, start_y = (
                self.x - get_central_piece(self.current_piece)[0],
                self.y - get_central_piece(self.current_piece)[1],
            )
            for y_offset, row in enumerate(self.current_piece):
                for x_offset, char in enumerate(row):
                    # print(start_x + x_offset, x, get_central_piece(current_piece))
                    if char != 0 and start_y + y_offset >= 0:
                        display_board[start_y + y_offset][start_x + x_offset] = (
                            self.current_char
                        )

            if self.has_ghost:
                ghost_y = self.y
                while self.can_place_piece(self.x, ghost_y + 1):
                    ghost_y += 1

                if ghost_y != self.y:
                    start_x, start_y = (
                        self.x - get_central_piece(self.current_piece)[0],
                        ghost_y - get_central_piece(self.current_piece)[1],
                    )
                    for y_offset, row in enumerate(self.current_piece):
                        for x_offset, char in enumerate(row):
                            if (
                                char != 0
                                and start_y + y_offset >= 0
                                and display_board[start_y + y_offset][
                                    start_x + x_offset
                                ]
                                == "  "
                            ):
                                display_board[start_y + y_offset][
                                    start_x + x_offset
                                ] = "\x1b[2m" + self.current_char

            # score_text = f"SCORE: {points:5d}"
            box_text = [
                "SCORE:      ",
                f"{self.points:5d}".ljust(12),
                "HIGH SCORE: ",
                f"{self.high_score:5d}".ljust(12),
            ] + [" " * 12]

            next_piece_text: list[str] = []
            x_offset = get_central_piece(self.next_piece)[0]
            for row in self.next_piece:
                next_piece_text.append(
                    "".join(
                        self.next_char if c != 0 else "  "
                        for c in [0] * math.ceil((6 - len(row)) / 2)
                        + row
                        + [0] * ((6 - len(row)) // 2)
                    )
                )
            for _ in range(5 - len(next_piece_text)):
                next_piece_text.append(" " * 12)

            show_game(display_board, top=next_piece_text, bottom=box_text)
            # time.sleep(0.2)
            self.redraw_event.clear()
            self.redraw_event.wait()

    def input_loop(self):
        while True:
            if self.game_over_event.is_set():
                break
            key = getkey()
            if not self.playing_event.is_set():
                continue
            match key:
                case keys.LEFT:
                    self.move_side(-1)

                case keys.RIGHT:
                    self.move_side(1)

                case keys.DOWN:
                    self.leniency_frame = False
                    self.move_down()

                case keys.UP:
                    self.rotate()

                case keys.SPACE:
                    while self.can_place_piece(self.x, self.y + 1):
                        self.move_down()
                    self.points += 100
                    self.leniency_frame = False
                    self.move_down()
            while getkey(blocking=False):
                pass

    def grav_loop(self):
        while True:
            if self.game_over_event.is_set():
                self.redraw_event.set()
                break
            self.move_down()
            time.sleep(0.35)
            self.playing_event.wait()

    def run(self):
        display_thread = Thread(target=self.display, daemon=True)
        grav_thread = Thread(target=self.grav_loop, daemon=True)
        input_thread = Thread(target=self.input_loop, daemon=True)
        display_thread.start()
        grav_thread.start()
        input_thread.run()

        if self.points > self.high_score:
            try:
                with open("tetris_stats.json", "r") as f:
                    data = json.load(f)
            except FileNotFoundError:
                data = {}
            data["high_score"] = self.points
            with open("tetris_stats.json", "w") as f:
                json.dump(data, f, indent=4)
