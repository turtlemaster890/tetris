from __future__ import annotations

import json
import math
import random
import time
from abc import ABC
from copy import copy
from dataclasses import dataclass
from threading import Event, Thread
from types import MethodType
from typing import Any, Self

from getkey import getkey, keys

from display import show_game, show_game_adaptive


class Cogg(ABC):
    description: str

    # @property
    # def display(self) -> str: ...

    display: property | str

    def place(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ):
        return current_score

    def post_place(self, game: RoguelikeTetris, redraw_event: Event):
        pass

    def clear_row(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        return current_score

    def finish_clear_row(
        self, game: RoguelikeTetris, redraw_event: Event, current_score: int
    ):
        return current_score

    def on_gain(self, game: RoguelikeTetris):
        pass

    def on_remove(self, game: RoguelikeTetris):
        pass


class RowCogg(Cogg):
    description = "Adds another row"

    display = "Row"

    def on_gain(self, game: RoguelikeTetris):
        game.board.insert(0, ["  "] * len(game.board[0]))
        game._piece_board.insert(0, [None] * len(game._piece_board[0]))

    def on_remove(self, game: RoguelikeTetris):
        del game.board[0]
        del game._piece_board[0]


class ShiftCogg(Cogg):
    description = "Shifts odd rows left a tile on place"

    # @property
    # def display(self) -> str:
    #     return "Shift"

    display = "Shift"

    def post_place(self, game: RoguelikeTetris, redraw_event: Event):
        time.sleep(0.05)
        for i, (row, piece_row) in enumerate(zip(game.board, game._piece_board)):
            if i % 2:
                continue
            if all(c == "  " for c in row):
                continue
            time.sleep(0.05)
            start = row[0]
            start_piece = piece_row[0]

            for j in range(len(row) - 1):
                row[j] = row[j + 1]
                piece_row[j] = piece_row[j + 1]
            row[-1] = start
            piece_row[-1] = start_piece
            redraw_event.set()


class LeapCogg(Cogg):
    description = "Rows can clear with 1 gap"

    # @property
    # def display(self) -> str:
    #     return "Leap"

    display = "Leap"

    def is_cleared_row(self, game: RoguelikeTetris, row: list[str]):
        return sum(1 for char in row if char != "  ") >= len(row) - 1

    def on_gain(self, game: RoguelikeTetris):
        func = MethodType(self.is_cleared_row, game)
        self.prev_func = game.is_cleared_row
        game.is_cleared_row = func

    def on_remove(self, game: RoguelikeTetris):
        game.is_cleared_row = self.prev_func


class FractureCogg(Cogg):
    description = "Each half of the board clears individually"

    display = "Fracture"

    def clean_rows(self, game: RoguelikeTetris):
        cleared_positions: list[tuple[int, int]] = []
        cleared_rows: int = 0
        game.playing_event.clear()
        for half in range(2):
            for row in range(len(game.board) - 1, -1, -1):
                # row -= 1
                # if row < 0:
                #     break
                if game.is_cleared_row(
                    game.board[row][
                        half * len(game.board[row]) // 2 : (half + 1)
                        * len(game.board[row])
                        // 2
                    ]
                ):
                    points = 0
                    # triggered_pieces = []
                    # self.board[row][0] = "━─"
                    # self.redraw_event.set()
                    for i in range(len(game.board[row]) // 2):
                        i += half * len(game.board[row]) // 2
                        time.sleep(0.05)
                        piece = game._piece_board[row][i]
                        # if piece is not None and piece not in triggered_pieces:
                        if piece is not None:
                            points = piece.clear_row(
                                game, i, row, game.redraw_event, points
                            )
                            for cogg in game.coggs:
                                points = cogg.clear_row(
                                    piece, game, i, row, game.redraw_event, points
                                )
                            # triggered_pieces.append(piece)
                            game._piece_board[row][i] = None
                            cleared_positions.append((i, row))

                        if i != 0 and i != half * len(game.board[row]) // 2:
                            game.board[row][i - 1] = "  "
                        game.board[row][i] = "━─"
                        game.redraw_event.set()
                    time.sleep(0.05)
                    game.board[row][(half + 1) * len(game.board[row]) // 2 - 1] = "  "
                    for cogg in game.coggs:
                        cogg.finish_clear_row(game, game.redraw_event, points)
                    game.redraw_event.set()
                    game.points += int(points * (1 + cleared_rows * 0.25))
                    cleared_rows += 1
                    # row = len(self.board)
                    # continue
        for position in sorted(cleared_positions, key=lambda p: p[1]):
            x, y = position
            for row in range(y, 0, -1):
                game.board[row][x] = game.board[row - 1][x]
                game._piece_board[row][x] = game._piece_board[row - 1][x]
            game.board[0][x] = "  "
            game._piece_board[0][x] = None
        # game._piece_board = [
        #     row for i, row in enumerate(game._piece_board) if i not in cleared_rows
        # ]
        # game.board = [row for i, row in enumerate(game.board) if i not in cleared_rows]
        # for _ in range(len(cleared_rows)):
        #     game.board.insert(0, ["  "] * len(game.board[0]))
        #     game._piece_board.insert(0, [None] * len(game._piece_board[0]))
        game.playing_event.set()

    def on_gain(self, game: RoguelikeTetris):
        func = MethodType(self.clean_rows, game)
        self.prev_func = game.clean_rows
        game.clean_rows = func

    def on_remove(self, game: RoguelikeTetris):
        assert self.prev_func
        game.clean_rows = self.prev_func


class CompoundCogg(Cogg):
    description = "Each tile of the same piece cleared gives more points"

    @property
    def display(self) -> str:
        if self._d is None:
            return "Compound"
        if self._d_timestamp + self._d_length < time.time():
            self._d = None
            return "Compound"
        return self._d

    def __init__(self) -> None:
        self.piece_points: dict[int, int] = {}
        self._d: str | None = None
        self._d_timestamp: float = -1
        self._d_length: float = 0

    def place(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ):
        return super().place(piece, game, x, y, redraw_event, current_score)

    def clear_row(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        if id(piece) not in self.piece_points:
            self.piece_points[id(piece)] = 0
        else:
            self.piece_points[id(piece)] += 5

        self._d = f"+{self.piece_points[id(piece)]}"
        self._d_timestamp = time.time()
        self._d_length = 0.5

        redraw_event.set()
        time.sleep(0.01)
        return current_score + self.piece_points[id(piece)]


class FlywheelCogg(Cogg):
    description = "Builds up points on place and releases them on clear"

    @property
    def display(self) -> str:
        return f"Fly +{self.momentum}"

    def __init__(self) -> None:
        self.momentum = 10

    def finish_clear_row(
        self, game: RoguelikeTetris, redraw_event: Event, current_score: int
    ):
        m = self.momentum
        self.momentum = 10
        time.sleep(0.01)
        return current_score + m

    def place(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ):
        self.momentum = int(self.momentum * 1.5)
        return super().place(piece, game, x, y, redraw_event, current_score)


COGG_LIST = (RowCogg, ShiftCogg, LeapCogg, FractureCogg, CompoundCogg, FlywheelCogg)


class PieceModifier(ABC):
    colour: int | str

    display: str | property

    description: str

    def place(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        return current_score + 100

    def clear_row(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        return current_score + 250


class ShopModifier(PieceModifier):
    colour = "38;2;226;227;161"

    def clear_row(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ):
        for i, row in enumerate(game._piece_board):
            for j, p in enumerate(row):
                if p == piece:
                    assert p is not None
                    p._modifier = None

        game.shop_event.set()

        return super().clear_row(piece, game, x, y, redraw_event, current_score)


class BombModifier(PieceModifier):
    colour = 91

    display = "Bomb"

    description = "Clears the area around the piece on placement"

    def place(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        hit_positions: set[tuple[int, int]] = set()
        x_start = x - get_central_piece(piece)[0]
        y_start = y - get_central_piece(piece)[1]
        piece_rows = list(piece)

        for y_offset, row in enumerate(piece_rows):
            for x_offset, c in enumerate(row):
                if c != 0:
                    for blast_y in range(
                        y_start + y_offset - 1, y_start + y_offset + 2
                    ):
                        if 0 <= blast_y < len(game.board):
                            for column in range(
                                x_start + x_offset - 1, x_start + x_offset + 2
                            ):
                                if (
                                    0 <= column < len(game.board[blast_y])
                                    and (column, blast_y) not in hit_positions
                                ):
                                    hit_positions.add((column, blast_y))
                                    game.board[blast_y][column] = "🔥"
                                    game._piece_board[blast_y][column] = None
                                    redraw_event.set()
                                    time.sleep(0.1)

        time.sleep(0.5)
        for hit_x, hit_y in hit_positions:
            game.board[hit_y][hit_x] = "  "
        redraw_event.set()
        return current_score


class HeavyModifier(PieceModifier):
    colour = 37

    display = "Heavy"

    description = "Tiles fall individually on place"

    def place(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        x_start = x - get_central_piece(piece)[0]
        y_start = y - get_central_piece(piece)[1]

        for y_offset, row in enumerate(iterable=piece[::-1]):
            y_offset = len(piece) - y_offset - 1
            for x_offset, c in enumerate(row):
                if c != 0:
                    current_y = y_start + y_offset
                    while game.can_place_piece(
                        x_start + x_offset, current_y + 1, [[1]]
                    ):
                        current_y += 1
                        game.board[current_y][x_start + x_offset] = game.board[
                            current_y - 1
                        ][x_start + x_offset]
                        game.board[current_y - 1][x_start + x_offset] = "  "
                        redraw_event.set()
                        time.sleep(0.1)
                    if current_y != y_start + y_offset:
                        #     game.board[current_y][x_start + x_offset] = game.board[y_start + y_offset][x_start + x_offset]
                        #     game.board[y_start + y_offset][x_start + x_offset] = "  "
                        game._piece_board[current_y][x_start + x_offset] = piece
                        game._piece_board[y_start + y_offset][x_start + x_offset] = None
                    #     redraw_event.set()
                    #     time.sleep(0.1)

        return super().place(piece, game, x, y, redraw_event, current_score)


class GhostModifier(PieceModifier):
    colour = 96

    display = "Ghost"

    description = "Entire piece clears when one tile is cleared"

    def clear_row(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        for i, row in enumerate(game._piece_board):
            for j, p in enumerate(row):
                if p == piece:
                    game.board[i][j] = "  "
                    game._piece_board[i][j] = None

        return super().clear_row(piece, game, x, y, redraw_event, current_score)


class RotModifier(PieceModifier):
    colour = 33

    display = "Rot"

    description = "Converts surrounding tiles to the same piece on clear"

    def clear_row(
        self,
        piece: Piece,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        # x_start = x - get_central_piece(piece)[0]
        # y_start = y - get_central_piece(piece)[1]

        # for y_offset, row in enumerate(piece):
        #     for x_offset, c in enumerate(row):
        #         if c != 0:
        #             for new_y in range(y_start + y_offset - 1, y_start + y_offset + 2):
        #                 if 0 <= new_y < len(game._piece_board):
        #                     for new_x in range(
        #                         x_start + x_offset - 1, x_start + x_offset + 2
        #                     ):
        #                         if (
        #                             0 <= new_x < len(game._piece_board[new_y])
        #                             and game._piece_board[new_y][new_x] is not None
        #                         ):
        #                             game._piece_board[new_y][new_x] = piece
        #                             game.board[new_y][new_x] = game.board[y][x]

        for new_y in range(y - 1, y + 2):
            if 0 <= new_y < len(game._piece_board):
                for new_x in range(x - 1, x + 2):
                    if (
                        0 <= new_x < len(game._piece_board[new_y])
                        and game._piece_board[new_y][new_x] is not None
                    ):
                        game._piece_board[new_y][new_x] = piece
                        game.board[new_y][new_x] = game.board[y][x]

        redraw_event.set()

        return super().clear_row(piece, game, x, y, redraw_event, current_score)


MODIFIER_LIST = (BombModifier, HeavyModifier, GhostModifier, RotModifier)


@dataclass
class Piece:
    _shape: list[list[int]]
    _modifier: PieceModifier | None = None

    def copy(self) -> Self:
        return copy(self)

    def place(
        self,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        if self._modifier:
            return self._modifier.place(self, game, x, y, redraw_event, current_score)
        return current_score + 100

    def clear_row(
        self,
        game: RoguelikeTetris,
        x: int,
        y: int,
        redraw_event: Event,
        current_score: int,
    ) -> int:
        if self._modifier:
            return self._modifier.clear_row(
                self, game, x, y, redraw_event, current_score
            )
        return current_score + 250

    def __getitem__(self, key):
        return self._shape[key]

    def __len__(self):
        return len(self._shape)

    def __iter__(self):
        return iter(self._shape)


# class PausyPiece(Piece):
#     def clear_row(self) -> int:
#         time.sleep(0.2)
#         return super().clear_row()


# class BombPiece(Piece):
#     def place(
#         self,
#         game: RoguelikeTetris,
#         x: int,
#         y: int,
#         redraw_event: Event,
#     ) -> int:
#         hit_positions: set[tuple[int, int]] = set()
#         x_start = x - get_central_piece(self)[0]
#         y_start = y - get_central_piece(self)[1]
#         piece_rows = list(self)

#         for y_offset, row in enumerate(piece_rows):
#             for x_offset, c in enumerate(row):
#                 if c != 0:
#                     for blast_y in range(
#                         y_start + y_offset - 1, y_start + y_offset + 2
#                     ):
#                         if 0 <= blast_y < len(game.board):
#                             for column in range(
#                                 x_start + x_offset - 1, x_start + x_offset + 2
#                             ):
#                                 if (
#                                     0 <= column < len(game.board[blast_y])
#                                     and (column, blast_y) not in hit_positions
#                                 ):
#                                     hit_positions.add((column, blast_y))
#                                     game.board[blast_y][column] = "🔥"
#                                     game._piece_board[blast_y][column] = None
#                                     redraw_event.set()
#                                     time.sleep(0.1)

#         time.sleep(0.5)
#         for hit_x, hit_y in hit_positions:
#             game.board[hit_y][hit_x] = "  "
#         redraw_event.set()
#         return 0


# class HeavyPiece(Piece):
#     def place(self, game: RoguelikeTetris, x: int, y: int, redraw_event: Event) -> int:
#         x_start = x - get_central_piece(self)[0]
#         y_start = y - get_central_piece(self)[1]

#         for y_offset, row in enumerate(self[::-1]):
#             y_offset = len(self) - y_offset - 1
#             for x_offset, c in enumerate(row):
#                 if c != 0:
#                     current_y = y_start + y_offset
#                     while game.can_place_piece(x_start + x_offset, current_y + 1, [[1]]):
#                         current_y += 1
#                         game.board[current_y][x_start + x_offset] = game.board[current_y - 1][x_start + x_offset]
#                         game.board[current_y - 1][x_start + x_offset] = "  "
#                         redraw_event.set()
#                         time.sleep(0.1)
#                     if current_y != y_start + y_offset:
#                     #     game.board[current_y][x_start + x_offset] = game.board[y_start + y_offset][x_start + x_offset]
#                     #     game.board[y_start + y_offset][x_start + x_offset] = "  "
#                         game._piece_board[current_y][x_start + x_offset] = self
#                         game._piece_board[y_start + y_offset][x_start + x_offset] = None
#                     #     redraw_event.set()
#                     #     time.sleep(0.1)

#         return super().place(game, x, y, redraw_event)


pieces: list[Piece] = [
    Piece([[1, 1, 1], [1, 0, 0], [0, 0, 0]]),
    Piece([[1, 1, 1], [0, 0, 1], [0, 0, 0]]),
    Piece([[0, 0, 0, 0], [0, 1, 1, 0], [0, 1, 1, 0], [0, 0, 0, 0]]),
    Piece([[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]]),
    Piece([[0, 1, 0], [1, 1, 1], [0, 0, 0]]),
    Piece([[1, 1, 0], [0, 1, 1], [0, 0, 0]]),
    Piece([[0, 1, 1], [1, 1, 0], [0, 0, 0]]),
    # BombPiece([[0, 0, 0], [0, 1, 0], [0, 0, 0]]),
]

# pieces: list[Piece] = [
#     Piece([[1, 1, 1], [1, 0, 0], [0, 0, 0]], HeavyModifier()),
#     Piece([[1, 1, 1], [0, 0, 1], [0, 0, 0]], HeavyModifier()),
#     Piece([[0, 0, 0, 0], [0, 1, 1, 0], [0, 1, 1, 0], [0, 0, 0, 0]], HeavyModifier()),
#     Piece([[0, 0, 0, 0], [1, 1, 1, 1], [0, 0, 0, 0], [0, 0, 0, 0]], HeavyModifier()),
#     Piece([[0, 1, 0], [1, 1, 1], [0, 0, 0]], HeavyModifier()),
#     Piece([[1, 1, 0], [0, 1, 1], [0, 0, 0]], HeavyModifier()),
#     Piece([[0, 1, 1], [1, 1, 0], [0, 0, 0]], HeavyModifier()),
#     # BombPiece([[0, 0, 0], [0, 1, 0], [0, 0, 0]]),
# ]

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


def get_central_piece(piece: Piece | list[list[int]]) -> tuple[int, int]:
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

        # self.piece_bag = pieces.copy()
        self.piece_bag: list[Piece] = []

        # random.shuffle(self.piece_bag)

        self.current_piece = self.get_piece()
        if self.current_piece._modifier:
            colour = self.current_piece._modifier.colour
        else:
            colour = 97
        self.current_char = (
            # f"\x1b[9{random.randint(0, self.max_colour)}m"
            f"\x1b[{colour}m" + random.choice(self.char_list) + "\x1b[0m"
        )

        self.next_piece = self.get_piece()
        if self.next_piece._modifier:
            colour = self.next_piece._modifier.colour
        else:
            colour = 97
        self.next_char = (
            # f"\x1b[9{random.randint(0, self.max_colour)}m"
            f"\x1b[{colour}m" + random.choice(self.char_list) + "\x1b[0m"
        )

        self.redraw_event = Event()

        self.playing_event = Event()
        self.playing_event.set()

        self.game_over_event = Event()

        self.leniency_frame = True

    def get_piece(self) -> Piece:
        if len(self.piece_bag) == 0:
            self.piece_bag = pieces.copy()
            random.shuffle(self.piece_bag)
        return self.piece_bag.pop()

    def can_place_piece(
        self, x: int, y: int, piece: Piece | list[list[int]] | None = None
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

    def lock_piece(self):
        start_x, start_y = (
            self.x - get_central_piece(self.current_piece)[0],
            self.y - get_central_piece(self.current_piece)[1],
        )
        for y_offset, row in enumerate(self.current_piece):
            for x_offset, char in enumerate(row):
                if char != 0:
                    if start_y + y_offset < 0:
                        self.game_over_event.set()
                        return
                    self.board[start_y + y_offset][start_x + x_offset] = (
                        self.current_char
                    )

        self.points += 100

    def move_down(self):
        if not self.can_place_piece(self.x, self.y + 1):
            if self.leniency_frame:
                self.leniency_frame = False
            else:
                if not self.can_place_piece(self.x, self.y):
                    self.game_over_event.set()
                self.leniency_frame = True

                self.lock_piece()

                self.redraw_event.set()

                self.current_piece = self.next_piece
                self.next_piece = self.get_piece()
                self.current_char = self.next_char
                if self.next_piece._modifier:
                    colour = self.next_piece._modifier.colour
                else:
                    colour = 97
                self.next_char = (
                    # f"\x1b[9{random.randint(0, self.max_colour)}m"
                    f"\x1b[{colour}m" + random.choice(self.char_list) + "\x1b[0m"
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
        new_piece = self.current_piece.copy()
        new_piece._shape = [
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
            if self.current_char != "  ":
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
                    # self.points += 100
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
        grav_thread.start()
        display_thread.start()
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


class RoguelikeTetris(PlayerControlledTetris):
    def __init__(
        self,
        charList: str | list = "❈❉❊✲✼✱✽❋❃",
        hasGhost: bool = True,
        maxColour: int = 7,
    ):
        self.char_list = charList
        self.has_ghost = hasGhost
        self.max_colour = maxColour
        self.full_piece_bag = pieces.copy() * 4
        self.selected_cogg: int = 0
        self.coggs: list[Cogg] = []
        self.shop_event = Event()
        self.reset()

    def reset(self):
        self._piece_board: list[list[Piece | None]] = [[None] * 10 for _ in range(12)]
        # self.coggs: list[Cogg] = [CompoundCogg(), FlywheelCogg(), FractureCogg()]
        # self.coggs: list[Cogg] = []
        self.coggs = []
        # self.add_cogg(FractureCogg())
        # self.add_cogg(LeapCogg())
        super().reset()
        # self.add_cogg(ShiftCogg())
        self.add_cogg(RowCogg())

    def add_cogg(self, cogg: Cogg):
        self.coggs.append(cogg)
        cogg.on_gain(self)

    def remove_cogg(self, cogg: Cogg):
        self.coggs.remove(cogg)
        cogg.on_remove(self)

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
            if self.current_char != "  ":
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
            for _ in range(4 - len(next_piece_text)):
                next_piece_text.append(" " * 12)

            cogg_display: list[str] = ["" for _ in range(2)]
            for i, cogg in enumerate(self.coggs):
                if i == self.selected_cogg:
                    cogg_display[0] += (
                        f"\x1b[7;39;103m{cogg.display[:4].ljust(4)}\x1b[0;39;49m "
                    )
                    cogg_display[1] += (
                        f"\x1b[7;39;103m{cogg.display[4:8].ljust(4)}\x1b[0;39;49m "
                    )
                else:
                    cogg_display[0] += (
                        f"\x1b[0;39;103m{cogg.display[:4].ljust(4)}\x1b[0;39;49m "
                    )
                    cogg_display[1] += (
                        f"\x1b[0;39;103m{cogg.display[4:8].ljust(4)}\x1b[0;39;49m "
                    )

            extra = 36 - (5 * len(self.coggs))
            cogg_display[0] += " " * extra
            cogg_display[1] += " " * extra

            # show_game(
            #     display_board, top=next_piece_text, bottom=box_text, header=cogg_display
            # )
            show_game_adaptive(
                display_board, top=next_piece_text, bottom=box_text, header=cogg_display
            )
            # time.sleep(0.2)
            self.redraw_event.clear()
            self.redraw_event.wait()

    def get_piece(self) -> Piece:
        if len(self.piece_bag) == 0:
            self.piece_bag = [piece.copy() for piece in self.full_piece_bag]
            for piece in self.piece_bag:
                if random.random() <= 0.25:
                    piece._modifier = random.choice(
                        [
                            HeavyModifier,
                            BombModifier,
                            GhostModifier,
                            RotModifier,
                            ShopModifier,
                        ]
                    )()
            random.shuffle(self.piece_bag)
        return self.piece_bag.pop()

    def lock_piece(self):
        self.playing_event.clear()
        start_x, start_y = (
            self.x - get_central_piece(self.current_piece)[0],
            self.y - get_central_piece(self.current_piece)[1],
        )
        for y_offset, row in enumerate(self.current_piece):
            for x_offset, char in enumerate(row):
                if char != 0:
                    if start_y + y_offset < 0:
                        self.game_over_event.set()
                        return
                    self.board[start_y + y_offset][start_x + x_offset] = (
                        self.current_char
                    )
                    self._piece_board[start_y + y_offset][start_x + x_offset] = (
                        self.current_piece
                    )

        self.current_char = "  "

        p = self.current_piece.place(
            self, self.x, self.y, self.redraw_event, current_score=self.points
        )
        for cogg in self.coggs:
            p = cogg.place(
                self.current_piece, self, self.x, self.y, self.redraw_event, p
            )
        self.points = p
        # s = self.current_piece.place(self, self.x, self.y, self.redraw_event, current_score)
        self.playing_event.set()
        # return s

    def can_place_piece(
        self, x: int, y: int, piece: Piece | list[list[int]] | None = None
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
                    if start_y + offset_y >= len(self._piece_board):
                        return False
                    #     return False
                    if start_x + offset_x < 0:
                        return False
                    if start_x + offset_x >= len(self._piece_board[0]):
                        return False
                    if start_y + offset_y < 0:
                        continue
                    if (
                        self._piece_board[start_y + offset_y][start_x + offset_x]
                        != None
                    ):
                        return False

        return True

    def is_cleared_row(self, row: list[str]):
        return all(char != "  " for char in row)

    def clean_rows(self):
        row = len(self.board)
        cleared_rows: list[int] = []
        self.playing_event.clear()
        for row in range(len(self.board) - 1, -1, -1):
            # row -= 1
            # if row < 0:
            #     break
            if self.is_cleared_row(self.board[row]):
                points = 0
                # triggered_pieces = []
                # self.board[row][0] = "━─"
                # self.redraw_event.set()
                for i in range(len(self.board[row])):
                    time.sleep(0.05)
                    piece = self._piece_board[row][i]
                    # if piece is not None and piece not in triggered_pieces:
                    if piece is not None:
                        points = piece.clear_row(
                            self, i, row, self.redraw_event, points
                        )
                        for cogg in self.coggs:
                            points = cogg.clear_row(
                                piece, self, i, row, self.redraw_event, points
                            )
                        # triggered_pieces.append(piece)
                        self._piece_board[row][i] = None
                    if i != 0:
                        self.board[row][i - 1] = "  "
                    self.board[row][i] = "━─"
                    self.redraw_event.set()
                time.sleep(0.05)
                self.board[row][-1] = "  "
                for cogg in self.coggs:
                    cogg.finish_clear_row(self, self.redraw_event, points)
                self.redraw_event.set()
                self.points += int(points * (1 + len(cleared_rows) * 0.25))
                cleared_rows.append(row)
                # row = len(self.board)
                # continue
        self._piece_board = [
            row for i, row in enumerate(self._piece_board) if i not in cleared_rows
        ]
        self.board = [row for i, row in enumerate(self.board) if i not in cleared_rows]
        for _ in range(len(cleared_rows)):
            self.board.insert(0, ["  "] * len(self.board[0]))
            self._piece_board.insert(0, [None] * len(self._piece_board[0]))
        self.playing_event.set()

    def move_down(self):
        if not self.can_place_piece(self.x, self.y + 1):
            if self.leniency_frame:
                self.leniency_frame = False
            else:
                if not self.can_place_piece(self.x, self.y):
                    self.game_over_event.set()
                self.leniency_frame = True

                self.lock_piece()

                self.redraw_event.set()

                self.current_piece = self.next_piece
                self.next_piece = self.get_piece()
                self.current_char = self.next_char
                if self.next_piece._modifier:
                    colour = self.next_piece._modifier.colour
                else:
                    colour = 97
                self.next_char = (
                    # f"\x1b[9{random.randint(0, self.max_colour)}m"
                    f"\x1b[{colour}m" + random.choice(self.char_list) + "\x1b[0m"
                )
                self.x, self.y = 4, 0
                self.current_rotation = 0

                if not self.can_place_piece(self.x, self.y):
                    self.game_over_event.set()

                self.clean_rows()

                self.playing_event.clear()
                for cogg in self.coggs:
                    cogg.post_place(self, self.redraw_event)
                self.playing_event.set()
        else:
            self.leniency_frame = True
            self.y += 1
        self.redraw_event.set()

        if self.shop_event.is_set():
            self.playing_event.clear()

    def shop(self):
        selection = 0
        coggs: list[Cogg] = [cogg() for cogg in random.choices(COGG_LIST, k=3)]
        modifiers: list[PieceModifier] = [
            modifier() for modifier in random.choices(MODIFIER_LIST, k=2)
        ]

        def chunks(s: str, n: int):
            for start in range(0, len(s), n):
                yield s[start : start + n]

        while True:
            if selection < len(coggs):
                selected_item: Cogg | PieceModifier = coggs[selection]
            else:
                selected_item: Cogg | PieceModifier = modifiers[selection - len(coggs)]

            coggs_display: list[list[str]] = []
            for i, cogg in enumerate(coggs):
                temp = [
                    list(chunks(cogg.display[:4].ljust(4), 2)),
                    list(chunks(cogg.display[4:8].ljust(4), 2)),
                ]

                if i != selection:
                    temp[0][0] = "\x1b[0;39;103m" + temp[0][0]
                    temp[0][-1] += "\x1b[0;39;49m"
                    temp[1][0] = "\x1b[0;39;103m" + temp[1][0]
                    temp[1][-1] += "\x1b[0;39;49m"
                else:
                    temp[0][0] = "\x1b[7;39;103m" + temp[0][0]
                    temp[0][-1] += "\x1b[0;39;49m"
                    temp[1][0] = "\x1b[7;39;103m" + temp[1][0]
                    temp[1][-1] += "\x1b[0;39;49m"

                coggs_display.extend(temp)

            modifier_display: list[str] = [""] * 2
            for i, modifier in enumerate(modifiers):
                modifier_display[0] += (
                    f"\x1b[0;39;103m{modifier.display[:4].ljust(4)}\x1b[0;39;49m "
                    if i != selection - len(coggs)
                    else f"\x1b[7;39;103m{modifier.display[:4].ljust(4)}\x1b[0;39;49m "
                )
                modifier_display[1] += (
                    f"\x1b[0;39;103m{modifier.display[4:8].ljust(4)}\x1b[0;39;49m "
                    if i != selection - len(coggs)
                    else f"\x1b[7;39;103m{modifier.display[4:8].ljust(4)}\x1b[0;39;49m "
                )

            description = [
                chunk.ljust(10) for chunk in chunks(selected_item.description, 10)
            ]

            remaining = len(description) + 5 - len(coggs_display)

            coggs_display.extend([["  "] * 2] * remaining)

            show_game_adaptive(
                coggs_display, top=description, bottom=modifier_display, header=[]
            )
            key = getkey()

            match key:
                case keys.LEFT:
                    selection -= 1
                    selection %= len(coggs) + len(modifiers)

                case keys.RIGHT:
                    selection += 1
                    selection %= len(coggs) + len(modifiers)

                case keys.ENTER:
                    if selection < len(coggs):
                        self.coggs.append(coggs[selection])
                        coggs[selection].on_gain(self)
                        del coggs[selection]
                    else:
                        del modifiers[selection - len(coggs)]

                    if selection >= len(coggs) + len(modifiers):
                        selection = len(coggs) + len(modifiers) - 1

                case keys.ESC | "\x1b":
                    self.shop_event.clear()
                    self.playing_event.set()
                    return

    def input_loop(self):
        while True:
            if self.shop_event.is_set():
                self.shop()
            else:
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
                        # self.points += 100
                        self.leniency_frame = False
                        self.move_down()
                while getkey(blocking=False):
                    pass
