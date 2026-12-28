def show_game(
    grid: list[list[str]] | None = None,
    top: list[str] | None = None,
    bottom: list[str] | None = None,
    header: list[str] | None = None,
):
    if grid is None:
        grid = [["  "] * 10] * 12
    if bottom is None:
        bottom = [" " * 12] * 5
    if top is None:
        top = [" " * 12] * 4
    if header is None:
        header = [" " * 36] * 2
    # fmt: off
    print(f"""
        ╔══════════════════════════════════════╗
        ║ {header[0]                         } ║
        ║ {header[1]                         } ║
        ║┌────────────────────┐ ╔════════════╗ ║
        ║│{"".join(grid[0])  }╞═╣{top[0]    }║ ║
        ║│{"".join(grid[1])  }│ ║{top[1]    }║ ║
        ╠╡{"".join(grid[2])  }│ ║{top[2]    }╟─╢
        ║│{"".join(grid[3])  }│ ║{top[3]    }║ ║
        ║│{"".join(grid[4])  }│ ╚════════════╝ ║
        ║│{"".join(grid[5])  }│ ┏━━━━━━━━━━━━┓ ║
        ║│{"".join(grid[6])  }│ ┃{bottom[0] }┃ ║
        ║│{"".join(grid[7])  }│ ┃{bottom[1] }┃ ║
        ║│{"".join(grid[8])  }│ ┃{bottom[2] }┃ ║
        ║│{"".join(grid[9])  }│ ┃{bottom[3] }┃ ║
        ║│{"".join(grid[10]) }│ ┃{bottom[4] }┃ ║
        ║│{"".join(grid[11]) }│ ┗━━━━━━━━━━━━┛ ║
        ╚╧════════════════════╧════════════════╝
        """)
    # fmt: on


# if __name__ == "__main__":
#     grid = [["  "] * 10] * 12
#     show_game(grid)
