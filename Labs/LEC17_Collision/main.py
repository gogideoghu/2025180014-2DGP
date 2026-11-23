from pathlib import Path
import os

# Run from this directory so all image and font paths work whether main.py is
# started from an IDE, a terminal, or the repository root.
os.chdir(Path(__file__).resolve().parent)

from pico2d import open_canvas, close_canvas
import game_framework

import play_mode as start_mode

open_canvas(1600, 600)
game_framework.run(start_mode)
close_canvas()

print("hi")