import re


def clean(txt: str) -> str:
    return re.sub("\x1b\\[[0-9;]*m", "", txt)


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


def show_game_adaptive(
    grid: list[list[str]],
    top: list[str] = [""] * 4,
    bottom: list[str] = [""] * 5,
    header: list[str] = [""] * 2,
):
    body_width = len(grid[0]) * 2 + len(clean(top[0])) + 8
    header_width = len(clean(header[0])) + 4 if len(header) > 0 else 0
    width = max(body_width, header_width)

    output = "╔" + "═" * (width - 2) + "╗"

    for line in header:
        extra = width - 4 - len(clean(line))
        output += "\n║ " + line + " " * extra + " ║"

    output += "\n║┌" + "─" * len(grid[0]) * 2 + "┐ ╔" + "═" * len(clean(top[0])) + "╗ ║"

    for i, line in enumerate(grid):
        current = "\n"
        if i == 2:
            current += "╠╡"
        else:
            current += "║│"
        current += "".join(line)

        if i == len(top):
            current += "│ ╚" + "═" * len(clean(top[0])) + "╝ ║"
        elif i == len(top) + 1:
            current += "│ ┏" + "━" * len(clean(bottom[0])) + "┓ ║"
        elif i == len(top) + len(bottom) + 2:
            current += "│ ┗" + "━" * len(clean(bottom[0])) + "┛ ║"
        else:
            if i == 0:
                current += "╞═╣"
            else:
                if i < len(top):
                    current += "│ ║"
                elif i - len(top) - 2 < len(bottom):
                    current += "│ ┃"
                else:
                    current += "│  "
            if i < len(top):
                current += top[i]
                if i == 2:
                    current += "╟─╢"
                else:
                    current += "║ ║"
            elif i > len(top) + 1 and i - len(top) - 2 < len(bottom):
                current += bottom[i - len(top) - 2]
                current += "┃ ║"
            else:
                current += " " * len(clean(bottom[0])) + "  ║"

        output += current

    output += (
        "\n╚╧" + "═" * len(grid[0]) * 2 + "╧" + "═" * (len(clean(bottom[0])) + 4) + "╝"
    )

    print(output)


# if __name__ == "__main__":
#     grid = [["  "] * 10] * 12
#     show_game(grid)
