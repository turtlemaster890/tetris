def show_game(grid: list[list[str]], top_box: list[str] | None = None):
    if top_box is None:
        top_box = [" " * 12] * 4
    print(f"""
        ╔══════════════════════════════════════╗
        ║┌────────────────────┐ ╔════════════╗ ║
        ║│{''.join(grid[0])  }╞═╣{top_box[0]}║ ║
        ║│{''.join(grid[1])  }│ ║{top_box[1]}║ ║
        ╠╡{''.join(grid[2])  }│ ║{top_box[2]}╟─╢
        ║│{''.join(grid[3])  }│ ║{top_box[3]}║ ║
        ║│{''.join(grid[4])  }│ ╚════════════╝ ║
        ║│{''.join(grid[5])  }│ ┏━━━━━━━━━━━━┓ ║
        ║│{''.join(grid[6])  }│ ┃            ┃ ║
        ║│{''.join(grid[7])  }│ ┃            ┃ ║
        ║│{''.join(grid[8])  }│ ┃            ┃ ║
        ║│{''.join(grid[9])  }│ ┃            ┃ ║
        ║│{''.join(grid[10]) }│ ┃            ┃ ║
        ║│{''.join(grid[11]) }│ ┗━━━━━━━━━━━━┛ ║
        ╚╧════════════════════╧════════════════╝
        """)

# if __name__ == "__main__":
#     grid = [["  "] * 10] * 12
#     show_game(grid)