<img width="311" height="214" alt="image" src="https://github.com/user-attachments/assets/1ab35ec9-62c6-42e3-8f5c-67990cf52ea5" />

# Tetro

A tetris roguelike! Very WIP right now

## Current features:

- Modifiers:

  Bomb: Red piece, explodes when placed and takes tiles around it

  Heavy: Gray piece, parts fall individually when placed (good for filling small gaps)

  Ghost: Blue / Cyan piece, entire piece is cleared when one tile of it clears

  Rot: WIP, yellow piece, propagates to surrounding pieces when cleared (for combos later)

- Tetris Gameplay:

  You can move the tetris pieces around (shocker I know)

- Settings:

  Stars: Choose between stars for the pieces or blocks

  Blink: Not really implemented but may work in some terminals, just silly

  Ghost: Decides whether or not the ghost block visual is there (where your block will be placed)

## How to play:

Download the latest release [here](https://github.com/turtlemaster890/tetris/releases), or clone locally and

```bash
pip install getkey
python main.py
```
